"""NYSE trading calendar helpers."""

from datetime import datetime, timedelta

import pandas_market_calendars as mcal

from config import LOCAL_TZ

nyse = mcal.get_calendar('NYSE')


def is_market_day(date=None):
    if date is None:
        date = datetime.now(LOCAL_TZ).date()
    return date in nyse.valid_days(start_date=date, end_date=date)


def is_last_trading_day_of_week(date=None):
    if date is None:
        date = datetime.now(LOCAL_TZ).date()
    next_day = date + timedelta(days=1)
    while next_day.weekday() < 5:
        if is_market_day(next_day):
            return False
        next_day += timedelta(days=1)
    return True
