from tweet_log import load_tweet_log, save_tweet_log, prune_tweet_log


def test_save_and_load_roundtrip(tmp_tweet_log):
    log = {'2026-05-25': {'Morning_low': True}}
    save_tweet_log(log)
    assert load_tweet_log() == log


def test_prune_empty_log(tmp_tweet_log):
    save_tweet_log({})
    assert prune_tweet_log() == {}
