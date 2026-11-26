"""Financial indicators, written with plain pandas so you can see the maths."""
from __future__ import annotations

import pandas as pd


def sma(close: pd.Series, window: int = 20) -> pd.Series:
    """Simple Moving Average: mean of the last `window` closes."""
    return close.rolling(window).mean()


def ema(close: pd.Series, span: int = 20) -> pd.Series:
    """Exponential Moving Average: recent prices weigh more."""
    return close.ewm(span=span, adjust=False).mean()


def rsi(close: pd.Series, window: int = 14) -> pd.Series:
    """Relative Strength Index (0-100). >70 often 'overbought', <30 'oversold'."""
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / window, adjust=False, min_periods=window).mean()
    avg_loss = loss.ewm(alpha=1 / window, adjust=False, min_periods=window).mean()
    rs = avg_gain / avg_loss
    out = 100 - 100 / (1 + rs)
    out[(avg_loss == 0) & avg_gain.notna()] = 100.0  # no losses at all
    return out


def macd(close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    """MACD = EMA(fast) - EMA(slow); signal = EMA of MACD; histogram = MACD - signal."""
    line = ema(close, fast) - ema(close, slow)
    sig = line.ewm(span=signal, adjust=False).mean()
    return pd.DataFrame({"MACD": line, "Signal": sig, "Hist": line - sig})


def bollinger(close: pd.Series, window: int = 20, num_std: float = 2.0) -> pd.DataFrame:
    """Bollinger Bands: SMA +/- k standard deviations (a volatility envelope)."""
    mid = close.rolling(window).mean()
    std = close.rolling(window).std()
    return pd.DataFrame({"Mid": mid, "Upper": mid + num_std * std, "Lower": mid - num_std * std})


def volatility(close: pd.Series) -> float:
    """Standard deviation of percentage returns, in percent (per bar)."""
    r = close.pct_change().dropna()
    return float(r.std() * 100) if len(r) > 1 else 0.0


def normalize(close: pd.Series) -> pd.Series:
    """Rebase to 100 at the start, to compare stocks with different prices."""
    return close / close.iloc[0] * 100
