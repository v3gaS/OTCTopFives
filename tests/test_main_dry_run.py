import asyncio
from unittest.mock import patch

import runtime
from main import run_update


def test_dry_run_does_not_persist_tweet_log(sample_csv, tmp_tweet_log):
    runtime.DRY_RUN = True
    runtime.FORCE_POST = True

    with patch('main.download_data', return_value=sample_csv):
        with patch('main.post_post') as mock_post:
            ok = asyncio.run(run_update('Morning'))
            mock_post.assert_not_called()

    assert load_tweet_log_safe(tmp_tweet_log) in ({}, None)


def load_tweet_log_safe(path):
    import json
    if not path.exists():
        return {}
    return json.loads(path.read_text())


def test_dry_run_returns_true_with_data(sample_csv, tmp_tweet_log):
    runtime.DRY_RUN = True
    runtime.FORCE_POST = True

    with patch('main.download_data', return_value=sample_csv):
        ok = asyncio.run(run_update('Morning'))
    assert ok is True
