"""SQLite persistence for daily top-5 history."""

import sqlite3
from datetime import datetime, timedelta

import pandas as pd

from config import DB_PATH, LOCAL_TZ


def setup_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS daily_top5
                 (date TEXT, symbol TEXT, price REAL, change_percent REAL,
                  volume INTEGER, category TEXT)''')
    conn.commit()
    conn.close()


def store_daily_top5(data_low, data_high, date):
    conn = sqlite3.connect(DB_PATH)
    conn.execute('DELETE FROM daily_top5 WHERE date = ?', (date,))
    for data in [data_low, data_high]:
        if data.empty:
            continue
        for _, row in data.iterrows():
            conn.execute(
                'INSERT INTO daily_top5 VALUES (?,?,?,?,?,?)',
                (date, row.Symbol, row.Price, row['Change %'], row.Vol,
                 'low' if row.Price <= 0.10 else 'high')
            )
    conn.commit()
    conn.close()


def get_weekly_top5():
    conn = sqlite3.connect(DB_PATH)
    now = datetime.now(LOCAL_TZ)
    end_date = now.strftime('%Y-%m-%d')
    start_date = (now - timedelta(days=7)).strftime('%Y-%m-%d')
    df = pd.read_sql_query('''
        SELECT symbol, AVG(price) as avg_price, AVG(change_percent) as avg_change,
               SUM(volume) as total_volume
        FROM daily_top5
        WHERE date BETWEEN ? AND ?
        GROUP BY symbol
        ORDER BY total_volume DESC
        LIMIT 5
    ''', conn, params=(start_date, end_date))
    conn.close()
    return df
