"""X OTC Top List Bot — scheduled OTC top lists for @play_wallst on X."""

import asyncio
from datetime import datetime

from data_grabber import download_data, process_data
from db import get_weekly_top5, setup_db, store_daily_top5
from logger import debug, error, info, warning
from market_calendar import is_last_trading_day_of_week, is_market_day
import runtime
from tweet_log import load_tweet_log, prune_tweet_log, save_tweet_log
from tweets import FOLLOW_TWEET, generate_tweet, generate_weekly_tweet
from x_api import post_post, verify_posting_access, verify_read_access

from config import (
    ENV_PATH,
    EVENING_UPDATE_TIME,
    LOCAL_TZ,
    MORNING_UPDATE_TIME,
)


def _tweet_specs(update_type, data_low, data_high):
    if update_type == "Morning":
        return [
            (data_low, "Top 5 OTC stocks on OPEN (.0025 to .10)", "low"),
            (data_high, "Top 5 OTC stocks on OPEN (.10 to 1.00)", "high"),
        ]
    if update_type == "Evening":
        return [
            (data_low, "Top 5 OTC stocks on CLOSE (.0025 to .10)", "low"),
            (data_high, "Top 5 OTC stocks on CLOSE (.10 to 1.00)", "high"),
        ]
    return None


def _persist_tweet_log(tweet_log, today, today_log):
    if runtime.DRY_RUN:
        return
    tweet_log[today] = today_log
    save_tweet_log(tweet_log)


def _post(text, reply_to_id=None):
    if runtime.DRY_RUN:
        label = 'reply' if reply_to_id else 'post'
        info(f"[DRY-RUN] Would {label} (reply_to={reply_to_id}):\n{text}")
        return f"dry-run-{abs(hash(text)) % 10**18}"

    return post_post(text, reply_to_id=reply_to_id)


async def run_update(update_type):
    info(f"Running {update_type} update" + (" [DRY-RUN]" if runtime.DRY_RUN else ""))
    csv_content = download_data()
    if not csv_content:
        error(f"{update_type} update skipped: failed to download OTC data")
        return False

    data_low, data_high = process_data(csv_content)
    today = datetime.now(LOCAL_TZ).strftime('%Y-%m-%d')

    tweet_specs = _tweet_specs(update_type, data_low, data_high)
    if not tweet_specs:
        warning(f"Unknown update type: {update_type}")
        return False

    tier_tweets = {}
    for data, header, tier in tweet_specs:
        tweet = generate_tweet(data, header)
        if tweet:
            tier_tweets[tier] = tweet

    if not tier_tweets:
        warning(f"{update_type} update skipped: no qualifying stocks found")
        return False

    tweet_log = load_tweet_log()
    today_log = dict(tweet_log.get(today, {}))
    last_post_id = today_log.get(f"{update_type}_last_id")
    posted_any = False

    for data, header, tier in tweet_specs:
        log_key = f"{update_type}_{tier}"
        if today_log.get(log_key) and not runtime.FORCE_POST:
            info(f"Skipping already-posted {log_key}")
            continue

        tweet = tier_tweets.get(tier)
        if not tweet:
            continue

        info(f"Tweet for {update_type} update will look like:\n{tweet}")
        post_id = _post(tweet, reply_to_id=last_post_id)
        if not post_id:
            error(f"{update_type} update incomplete: failed to post {log_key}")
            return False

        posted_any = True
        today_log[log_key] = True
        if not today_log.get(f"{update_type}_root_id"):
            today_log[f"{update_type}_root_id"] = post_id
        today_log[f"{update_type}_last_id"] = post_id
        _persist_tweet_log(tweet_log, today, today_log)
        last_post_id = post_id
        if not runtime.DRY_RUN:
            await asyncio.sleep(2)

    expected_keys = {f"{update_type}_{tier}" for tier in tier_tweets}
    follow_key = f"{update_type}_follow"
    expected_keys.add(follow_key)

    if not today_log.get(follow_key) or runtime.FORCE_POST:
        if last_post_id:
            info(f"Follow CTA for {update_type} update will look like:\n{FOLLOW_TWEET}")
            follow_id = _post(FOLLOW_TWEET, reply_to_id=last_post_id)
            if not follow_id:
                error(f"{update_type} update incomplete: failed to post follow CTA")
                return False

            posted_any = True
            today_log[follow_key] = True
            today_log[f"{update_type}_last_id"] = follow_id
            _persist_tweet_log(tweet_log, today, today_log)
            if not runtime.DRY_RUN:
                await asyncio.sleep(2)
    elif today_log.get(follow_key):
        pass

    if all(today_log.get(key) for key in expected_keys):
        today_log[update_type] = True
        _persist_tweet_log(tweet_log, today, today_log)
        if not runtime.DRY_RUN:
            store_daily_top5(data_low, data_high, today)
        else:
            info("[DRY-RUN] Would store daily top-5 to database")
        return True

    if posted_any:
        error(f"{update_type} update incomplete: not all tiers posted")
    return False


async def run_weekly_update():
    info("Running weekly update" + (" [DRY-RUN]" if runtime.DRY_RUN else ""))
    try:
        weekly_data = get_weekly_top5()
        if weekly_data.empty:
            warning("Weekly update skipped: no data in database for the past 7 days")
            return False

        tweet = generate_weekly_tweet(weekly_data)
        if not tweet:
            return False

        info(f"Weekly update tweet will look like:\n{tweet}")
        if _post(tweet):
            if not runtime.DRY_RUN:
                today = datetime.now(LOCAL_TZ).strftime('%Y-%m-%d')
                tweet_log = load_tweet_log()
                today_log = dict(tweet_log.get(today, {}))
                today_log['weekly'] = True
                _persist_tweet_log(tweet_log, today, today_log)
            return True

        error("Weekly update failed: tweet did not post")
        return False
    except Exception as e:
        error(f"Unexpected error in run_weekly_update: {str(e)}")
        return False


async def run_preview():
    info("Preview mode — downloading OTC data...")
    csv_content = download_data()
    if not csv_content:
        error("Preview failed: could not download OTC data")
        return 1

    data_low, data_high = process_data(csv_content)
    for update_type in ('Morning', 'Evening'):
        print(f"\n{'=' * 60}\n  {update_type} preview\n{'=' * 60}")
        tweet_specs = _tweet_specs(update_type, data_low, data_high)
        if not tweet_specs:
            continue
        for data, header, tier in tweet_specs:
            tweet = generate_tweet(data, header)
            if tweet:
                print(f"\n--- {tier} tier ---\n{tweet}\n({len(tweet)} chars)")
            else:
                print(f"\n--- {tier} tier ---\n(no qualifying stocks)")
        print(f"\n--- follow CTA ---\n{FOLLOW_TWEET}\n({len(FOLLOW_TWEET)} chars)")

    weekly = generate_weekly_tweet(get_weekly_top5())
    print(f"\n{'=' * 60}\n  Weekly preview (from DB)\n{'=' * 60}")
    if weekly:
        print(f"\n{weekly}\n({len(weekly)} chars)")
    else:
        print("\n(no weekly data in database)")
    return 0


async def scheduled_job():
    now = datetime.now(LOCAL_TZ)
    today = now.date()
    today_str = today.strftime('%Y-%m-%d')
    current_time = now.time()

    if not is_market_day(today):
        debug(f"{today} is not a market day. Skipping updates.")
        return

    tweet_log = load_tweet_log()
    today_log = tweet_log.get(today_str, {})

    if current_time >= MORNING_UPDATE_TIME and not today_log.get('Morning'):
        info("Morning update condition met. Running update...")
        await run_update('Morning')
        tweet_log = load_tweet_log()
        today_log = tweet_log.get(today_str, {})

    if current_time >= EVENING_UPDATE_TIME:
        if not today_log.get('Evening'):
            info("Evening update condition met. Running update...")
            await run_update('Evening')
            tweet_log = load_tweet_log()
            today_log = tweet_log.get(today_str, {})

        if is_last_trading_day_of_week(today) and not today_log.get('weekly'):
            info("Weekly update condition met. Running update...")
            await run_weekly_update()


def spinner():
    while True:
        for char in '|/-\\':
            yield char


async def display_spinner():
    spin = spinner()
    while True:
        print(f"\rScript running {next(spin)}", end='', flush=True)
        await asyncio.sleep(1)


async def run_scheduler(skip_auth_check=False):
    setup_db()
    prune_tweet_log()
    info("Script started" + (" [DRY-RUN]" if runtime.DRY_RUN else ""))
    if not skip_auth_check and not runtime.DRY_RUN:
        try:
            verify_read_access()
        except Exception as e:
            warning(f"X API read verification failed: {e}")
        try:
            verify_posting_access()
        except Exception as e:
            warning(f"X API posting not ready yet: {e}")
    info(
        f"Schedule (ET): Morning {MORNING_UPDATE_TIME}, "
        f"Evening {EVENING_UPDATE_TIME}, Weekly on last trading day"
    )
    spinner_task = asyncio.create_task(display_spinner())
    try:
        print("\r", end="")
        await scheduled_job()

        while True:
            await asyncio.sleep(60)
            print("\r", end="")
            await scheduled_job()
    except KeyboardInterrupt:
        spinner_task.cancel()
        print("\rScript stopped.")
    except Exception as e:
        spinner_task.cancel()
        error(f"An error occurred: {str(e)}")
        print(f"\rAn error occurred: {str(e)}")
    finally:
        spinner_task.cancel()
        try:
            await spinner_task
        except asyncio.CancelledError:
            pass


async def run_cli(args):
    if args.preview:
        return await run_preview()

    if args.once:
        setup_db()
        if args.once == 'weekly':
            ok = await run_weekly_update()
        else:
            ok = await run_update(args.once)
        return 0 if ok else 1

    await run_scheduler(skip_auth_check=args.skip_auth_check)
    return 0


if __name__ == '__main__':
    from cli import main as cli_main
    cli_main()
