import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

FIXTURES = Path(__file__).parent / 'fixtures'


@pytest.fixture
def sample_csv():
    return (FIXTURES / 'sample_otc.csv').read_text()


@pytest.fixture
def tmp_tweet_log(tmp_path, monkeypatch):
    log_path = tmp_path / 'tweet_log.json'
    monkeypatch.setattr('config.TWEET_LOG_PATH', str(log_path))
    monkeypatch.setattr('tweet_log.TWEET_LOG_PATH', str(log_path))
    return log_path


@pytest.fixture
def tmp_db(tmp_path, monkeypatch):
    db_path = tmp_path / 'test.db'
    monkeypatch.setattr('config.DB_PATH', str(db_path))
    monkeypatch.setattr('db.DB_PATH', str(db_path))
    return db_path


@pytest.fixture(autouse=True)
def reset_runtime():
    import runtime
    runtime.DRY_RUN = False
    runtime.FORCE_POST = False
    yield
    runtime.DRY_RUN = False
    runtime.FORCE_POST = False
