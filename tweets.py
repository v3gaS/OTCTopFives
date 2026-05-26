"""Tweet formatting for X OTC Top List Bot."""

from datetime import datetime

import pandas as pd

from config import LOCAL_TZ
from logger import warning

FOLLOW_TWEET = (
    "📣 If these OTC top 5 posts help you, please follow.\n\n"
    "It costs real money to bring this data to X every day — "
    "your follow helps keep these updates coming. Thank you! 🙏"
)

HASHTAGS = "\n#OTC #pennystock #PlayingWallStreet"


def format_tweet_date():
    now = datetime.now(LOCAL_TZ)
    return f"{now:%b} {now.day}"


def format_volume(volume):
    if pd.isna(volume) or volume <= 0:
        return None
    volume = float(volume)
    if volume >= 1_000_000:
        return f"{volume / 1_000_000:.1f}M"
    if volume >= 1_000:
        return f"{volume / 1_000:.0f}K"
    return f"{int(volume):,}"


def generate_tweet(data, header):
    if data.empty:
        return None
    date_str = format_tweet_date()
    tweet_text = f"📊 {header} · {date_str}\n\n"
    lines = 0
    for _, row in data.iterrows():
        formatted_volume = format_volume(row['Vol'])
        if not formatted_volume:
            continue
        tweet_text += (
            f"${row['Symbol']} - ${row['Price']:.4f} "
            f"({row['Change %']:+.2f}%) - VOL {formatted_volume}\n"
        )
        lines += 1
    if lines == 0:
        return None
    tweet_text += HASHTAGS
    if len(tweet_text) > 280:
        warning(f"Tweet exceeds 280 characters ({len(tweet_text)}): {header}")
        return None
    return tweet_text


def generate_weekly_tweet(weekly_data):
    if weekly_data.empty:
        return None
    date_str = format_tweet_date()
    tweet = f"📊 Top 5 OTC stocks this WEEK (.0025 to 1.00) · {date_str}\n\n"
    lines = 0
    for _, row in weekly_data.iterrows():
        formatted_volume = format_volume(row['total_volume'])
        if not formatted_volume:
            continue
        tweet += (
            f"${row.symbol} - ${row.avg_price:.4f} "
            f"({row.avg_change:+.2f}%) - VOL {formatted_volume}\n"
        )
        lines += 1
    if lines == 0:
        return None
    tweet += HASHTAGS
    if len(tweet) > 280:
        warning(f"Weekly tweet exceeds 280 characters ({len(tweet)})")
        return None
    return tweet
