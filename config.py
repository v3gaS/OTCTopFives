"""Central paths, schedule, and ranking constants for X OTC Top List Bot."""

import os
from datetime import time

import pytz

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(ROOT_DIR, '_DATA')
LOGS_DIR = os.path.join(ROOT_DIR, '_logs')

ENV_PATH = os.path.join(DATA_DIR, '.env')
ENV_EXAMPLE = os.path.join(DATA_DIR, '.env.example')
DB_PATH = os.path.join(DATA_DIR, 'otc_data.db')
TWEET_LOG_PATH = os.path.join(LOGS_DIR, 'tweet_log.json')
TOKEN_PATH = os.path.join(DATA_DIR, 'x_oauth2_token.json')

LOCAL_TZ = pytz.timezone('America/New_York')
MORNING_UPDATE_TIME = time(10, 30)
EVENING_UPDATE_TIME = time(16, 0)
TWEET_LOG_RETENTION_DAYS = 90

# Tier filters (data_grabber.py)
MIN_LOW_VOLUME = 1_000_000
MIN_HIGH_VOLUME = 100_000
LOW_PRICE_MIN = 0.0025
LOW_PRICE_MAX = 0.10
HIGH_PRICE_MIN = 0.10
HIGH_PRICE_MAX = 1.00

RANK_VOLUME_WEIGHT = 0.7
RANK_CHANGE_WEIGHT = 0.3
