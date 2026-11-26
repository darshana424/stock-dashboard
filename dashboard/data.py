"""Data layer: download stock prices with `requests` and turn them into a pandas DataFrame.

Source: Yahoo Finance's public "chart" endpoint (no API key needed). It is an
unofficial endpoint, so it can change or rate-limit; `generate_demo_data` is
the offline fallback so the app always works.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import requests

BASE_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
HEADERS = {"User-Agent": "Mozilla/5.0 (stock-dashboard learning project)"}

# label -> (range, interval). Short ranges use minute bars = "live" feel.
PERIODS = {
    "1 Day (1m)": ("1d", "1m"),
    "5 Days (5m)": ("5d", "5m"),
    "1 Month (30m)": ("1mo", "30m"),
    "6 Months (1d)": ("6mo", "1d"),
    "1 Year (1d)": ("1y", "1d"),
    "5 Years (1wk)": ("5y", "1wk"),
}


class DataError(Exception):
    """Raised when data cannot be fetched or parsed."""


def parse_chart_json(payload: dict) -> tuple[pd.DataFrame, dict]:
    """Convert Yahoo's JSON into (OHLCV DataFrame, meta dict)."""
    chart = payload.get("chart", {})
    if chart.get("error"):
        raise DataError(chart["error"].get("description", "API error"))
    results = chart.get("result")
    if not results:
        raise DataError("No data returned (check the ticker symbol).")

    result = results[0]
    meta = result.get("meta", {})
    timestamps = result.get("timestamp")
    if not timestamps:
        raise DataError("No price history for this range.")

    quote = result["indicators"]["quote"][0]
    df = pd.DataFrame(
        {
            "Open": quote["open"],
            "High": quote["high"],
            "Low": quote["low"],
            "Close": quote["close"],
            "Volume": quote["volume"],
        },
        # timestamps are UTC seconds; convert to the exchange's local time
        index=pd.to_datetime(timestamps, unit="s", utc=True),
    )
    tz = meta.get("exchangeTimezoneName")
    if tz:
        df.index = df.index.tz_convert(tz)
    df.index.name = "Time"
    df = df.dropna(subset=["Close"])  # market breaks give None values
    if df.empty:
        raise DataError("Price history is empty.")
    return df, meta


def fetch_stock(symbol: str, range_: str = "1d", interval: str = "1m",
                timeout: int = 10) -> tuple[pd.DataFrame, dict]:
    """Download one symbol. Raises DataError on any failure."""
    try:
        resp = requests.get(
            BASE_URL.format(symbol=symbol.upper().strip()),
            params={"range": range_, "interval": interval},
            headers=HEADERS,
            timeout=timeout,  # ALWAYS set a timeout, or a slow server freezes your app
        )
    except requests.RequestException as exc:
        raise DataError(f"Network error: {exc}") from exc

    if resp.status_code == 429:
        raise DataError("Rate limited by the data provider. Wait a bit and retry.")
    if resp.status_code == 404:
        raise DataError(f"Symbol '{symbol}' not found.")
    if resp.status_code != 200:
        raise DataError(f"HTTP {resp.status_code} from data provider.")
    try:
        payload = resp.json()
    except ValueError as exc:
        raise DataError("Provider returned invalid JSON.") from exc
    return parse_chart_json(payload)


def quote_summary(df: pd.DataFrame, meta: dict) -> dict:
    """Headline numbers for the metric cards."""
    last = float(df["Close"].iloc[-1])
    prev = meta.get("chartPreviousClose") or meta.get("previousClose")
    if not prev:  # fall back to first bar of the range
        prev = float(df["Close"].iloc[0])
    change = last - prev
    return {
        "price": last,
        "change": change,
        "pct": change / prev * 100 if prev else 0.0,
        "high": float(df["High"].max()),
        "low": float(df["Low"].min()),
        "volume": int(df["Volume"].fillna(0).sum()),
        "currency": meta.get("currency", ""),
        "name": meta.get("longName") or meta.get("shortName") or meta.get("symbol", ""),
    }


def generate_demo_data(symbol: str, periods: int = 300, freq: str = "5min",
                       seed: int | None = None) -> tuple[pd.DataFrame, dict]:
    """Synthetic random-walk prices so the app works offline / when API is down."""
    rng = np.random.default_rng(seed if seed is not None else abs(hash(symbol)) % (2**32))
    returns = rng.normal(0.0002, 0.004, periods)
    close = 100 * np.exp(np.cumsum(returns))
    open_ = np.concatenate([[100], close[:-1]])
    spread = np.abs(rng.normal(0, 0.002, periods)) * close
    df = pd.DataFrame(
        {
            "Open": open_,
            "High": np.maximum(open_, close) + spread,
            "Low": np.minimum(open_, close) - spread,
            "Close": close,
            "Volume": rng.integers(10_000, 500_000, periods),
        },
        index=pd.date_range(end=pd.Timestamp.now().floor("min"), periods=periods, freq=freq),
    )
    df.index.name = "Time"
    meta = {"currency": "USD", "longName": f"{symbol.upper()} (demo data)",
            "chartPreviousClose": float(open_[0])}
    return df, meta
