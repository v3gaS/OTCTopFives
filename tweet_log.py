"""Post deduplication log for crash-safe scheduling."""

import json
import os
from datetime import datetime, timedelta

from config import LOCAL_TZ, TWEET_LOG_PATH, TWEET_LOG_RETENTION_DAYS
from logger import error, info
from market_calendar import is_market_day


def load_tweet_log():
    if os.path.exists(TWEET_LOG_PATH):
        try:
            with open(TWEET_LOG_PATH, 'r') as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            error(f"Tweet log is corrupt ({TWEET_LOG_PATH}): {e}")
    return {}


def save_tweet_log(log):
    os.makedirs(os.path.dirname(TWEET_LOG_PATH), exist_ok=True)
    with open(TWEET_LOG_PATH, 'w') as f:
        json.dump(log, f, indent=2)


def prune_tweet_log(log=None):
    log = log if log is not None else load_tweet_log()
    cutoff = (datetime.now(LOCAL_TZ) - timedelta(days=TWEET_LOG_RETENTION_DAYS)).date()
    pruned = {}
    removed = 0
    for date_str, entry in log.items():
        try:
            entry_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            removed += 1
            continue
        if entry_date >= cutoff and is_market_day(entry_date):
            pruned[date_str] = entry
        else:
            removed += 1
    if removed:
        info(f"Pruned {removed} stale/non-trading-day entries from tweet log")
    save_tweet_log(pruned)
    return pruned
