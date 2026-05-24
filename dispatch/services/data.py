from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

import numpy as np
import pandas as pd
import requests


@dataclass(frozen=True)
class SolarRequest:
    lat: float
    lon: float
    capacity_kw: float
    start_date: dt.date
    end_date: dt.date
    token: str


def fetch_solar_hourly(request: SolarRequest) -> pd.Series:
    url = "https://www.renewables.ninja/api/data/pv"
    params = {
        "lat": request.lat,
        "lon": request.lon,
        "date_from": request.start_date.isoformat(),
        "date_to": request.end_date.isoformat(),
        "dataset": "merra2",
        "capacity": request.capacity_kw,
        "system_loss": 0.1,
        "tilt": 30,
        "azim": 180,
        "format": "json",
    }
    headers = {"Authorization": f"Token {request.token}"}

    response = requests.get(url, params=params, headers=headers, timeout=30)
    response.raise_for_status()
    payload = response.json()
    data = payload.get("data", {})

    series = pd.Series(data, dtype=float)
    series.index = pd.to_datetime(series.index)
    series = series.sort_index()
    series = series.clip(lower=0.0)
    return series


def resample_hourly_to_15min(hourly: pd.Series, index_15: pd.DatetimeIndex) -> pd.Series:
    hourly = hourly.reindex(
        pd.date_range(index_15[0], index_15[-1], freq="60min"),
        method=None,
    )
    hourly = hourly.interpolate(method="time")
    fifteen = hourly.reindex(index_15).interpolate(method="time")
    return fifteen.clip(lower=0.0)


def make_time_index(start: dt.datetime, periods: int) -> pd.DatetimeIndex:
    return pd.date_range(start=start, periods=periods, freq="15min")


def make_tou_price(index: pd.DatetimeIndex) -> pd.Series:
    hours = index.hour
    is_day = (hours >= 9) & (hours < 23)
    prices = np.where(is_day, 0.30, 0.15)
    return pd.Series(prices, index=index)


def make_synthetic_load(index: pd.DatetimeIndex, peak_kw: float) -> pd.Series:
    hours = index.hour + index.minute / 60.0
    base = 70.0
    morning = 25.0 * np.exp(-((hours - 8.0) / 2.5) ** 2)
    afternoon = 90.0 * np.exp(-((hours - 16.0) / 3.0) ** 2)
    evening = 15.0 * np.exp(-((hours - 21.0) / 2.0) ** 2)
    raw = base + morning + afternoon + evening

    weekend = index.dayofweek >= 5
    raw = np.where(weekend, raw * 1.1, raw)

    series = pd.Series(raw, index=index)
    scale = peak_kw / series.max()
    return series * scale


def make_synthetic_solar(index: pd.DatetimeIndex, peak_kw: float) -> pd.Series:
    hours = index.hour + index.minute / 60.0
    daylight = (hours >= 6.0) & (hours <= 19.0)
    shape = np.zeros(len(index))
    shape[daylight] = np.sin((hours[daylight] - 6.0) / 13.0 * np.pi)
    shape = np.clip(shape, 0.0, None)

    seasonal = 0.95
    series = pd.Series(shape * seasonal, index=index)
    scale = peak_kw / series.max()
    return series * scale
