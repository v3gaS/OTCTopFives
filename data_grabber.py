import csv
import io
import random
import time

import numpy as np
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from config import (
    HIGH_PRICE_MAX,
    HIGH_PRICE_MIN,
    LOW_PRICE_MAX,
    LOW_PRICE_MIN,
    MIN_HIGH_VOLUME,
    MIN_LOW_VOLUME,
    RANK_CHANGE_WEIGHT,
    RANK_VOLUME_WEIGHT,
)
from logger import error, info


def create_session_with_retries():
    session = requests.Session()
    retries = Retry(total=5, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504])
    session.mount('https://', HTTPAdapter(max_retries=retries))
    return session


def get_random_user_agent():
    user_agents = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
        '(KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 '
        '(KHTML, like Gecko) Version/14.1.1 Safari/605.1.15',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0',
    ]
    return random.choice(user_agents)


def download_data():
    info("Starting download_data function")
    url = 'https://www.otcmarkets.com/research/stock-screener/api/downloadCSV'

    session = create_session_with_retries()

    headers = {
        'User-Agent': get_random_user_agent(),
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Referer': 'https://www.otcmarkets.com/',
        'DNT': '1',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
    }

    try:
        info(f"Sending request to OTC Markets: {url}")
        time.sleep(random.uniform(1, 3))
        start_time = time.time()
        response = session.get(url, headers=headers, timeout=60)
        end_time = time.time()
        info(f"Request completed in {end_time - start_time:.2f} seconds")

        response.raise_for_status()

        info(f"Response status code: {response.status_code}")
        info(f"Response content length: {len(response.text)} characters")

        if 'text/csv' in response.headers.get('Content-Type', ''):
            csv_content = response.text
        else:
            try:
                csv_file = io.StringIO(response.text)
                csv.reader(csv_file)
                csv_content = response.text
            except csv.Error:
                error("The response content is not in CSV format")
                return None

        return csv_content

    except requests.Timeout as e:
        error(f"Request timed out: {e}")
    except requests.ConnectionError as e:
        error(f"Connection error: {e}")
    except requests.RequestException as e:
        error(f"Error during web scraping: {e}")
    except Exception as e:
        error(f"Unexpected error: {e}")

    return None


def process_data(csv_content):
    df = pd.read_csv(io.StringIO(csv_content))

    df['Price'] = pd.to_numeric(df['Price'], errors='coerce')
    df['Vol'] = pd.to_numeric(df['Vol'], errors='coerce')

    def clean_change_percent(value):
        if pd.isna(value):
            return np.nan
        if isinstance(value, str):
            return pd.to_numeric(value.replace('%', ''), errors='coerce')
        return value

    df['Change %'] = df['Change %'].apply(clean_change_percent)

    data_low = df[
        (df['Price'] >= LOW_PRICE_MIN) &
        (df['Price'] <= LOW_PRICE_MAX) &
        (df['Vol'] >= MIN_LOW_VOLUME) &
        (df['Change %'] > 0)
    ].copy()

    data_high = df[
        (df['Price'] > HIGH_PRICE_MIN) &
        (df['Price'] <= HIGH_PRICE_MAX) &
        (df['Vol'] >= MIN_HIGH_VOLUME) &
        (df['Change %'] > 0)
    ].copy()

    data_low = _rank_top5(data_low)
    if not data_low.empty:
        data_high = data_high[~data_high['Symbol'].isin(data_low['Symbol'])]
    data_high = _rank_top5(data_high)

    return data_low, data_high


def _rank_top5(data):
    if data.empty:
        return pd.DataFrame()

    data = data.copy()
    data['Vol_norm'] = data['Vol'] / data['Vol'].max()
    data['Change_norm'] = data['Change %'] / data['Change %'].max()
    data['Score'] = (
        (RANK_VOLUME_WEIGHT * data['Vol_norm']) +
        (RANK_CHANGE_WEIGHT * data['Change_norm'])
    )
    return data.sort_values('Score', ascending=False).head(5)


if __name__ == "__main__":
    info("Running data processing test...")
    csv_content = download_data()
    if csv_content:
        data_low, data_high = process_data(csv_content)
        print("Data Low:")
        print(data_low)
        print("\nData High:")
        print(data_high)
    else:
        error("Failed to download data.")
