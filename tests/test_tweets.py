import pandas as pd

from tweets import format_volume, generate_tweet, generate_weekly_tweet, FOLLOW_TWEET


def test_format_volume_millions():
    assert format_volume(1_250_000) == '1.2M'


def test_format_volume_thousands():
    assert format_volume(50_000) == '50K'


def test_format_volume_small():
    assert format_volume(500) == '500'


def test_format_volume_zero():
    assert format_volume(0) is None


def test_generate_tweet_skips_zero_volume():
    df = pd.DataFrame([
        {'Symbol': 'X', 'Price': 0.05, 'Vol': 0, 'Change %': 5.0},
    ])
    assert generate_tweet(df, 'Test header') is None


def test_generate_tweet_under_280_chars(sample_csv):
    from data_grabber import process_data
    low, _ = process_data(sample_csv)
    tweet = generate_tweet(low, 'Top 5 OTC stocks on OPEN (.0025 to .10)')
    assert tweet is not None
    assert len(tweet) <= 280
    assert '#OTC' in tweet


def test_follow_tweet_length():
    assert len(FOLLOW_TWEET) <= 280


def test_generate_weekly_tweet():
    df = pd.DataFrame([
        {'symbol': 'AAA', 'avg_price': 0.05, 'avg_change': 2.0, 'total_volume': 5_000_000},
    ])
    tweet = generate_weekly_tweet(df)
    assert tweet is not None
    assert '$AAA' in tweet
