import pandas as pd
import pytest

from dashboard import indicators as ind


def s(*v):
    return pd.Series(v, dtype=float)


def test_sma():
    out = ind.sma(s(1, 2, 3, 4, 5), 3)
    assert out.isna().sum() == 2
    assert list(out.dropna()) == [2, 3, 4]


def test_ema_first_value_is_price():
    assert ind.ema(s(10, 20, 30), 3).iloc[0] == 10


def test_rsi_all_up_is_100():
    assert ind.rsi(pd.Series(range(1, 40), dtype=float), 14).iloc[-1] == 100


def test_rsi_all_down_is_0():
    assert ind.rsi(pd.Series(range(40, 1, -1), dtype=float), 14).iloc[-1] == pytest.approx(0)


def test_rsi_in_range():
    import numpy as np
    r = ind.rsi(pd.Series(np.random.default_rng(1).normal(100, 2, 200)).cumsum() + 500).dropna()
    assert ((r >= 0) & (r <= 100)).all()


def test_macd_hist_is_difference():
    m = ind.macd(pd.Series(range(1, 60), dtype=float))
    assert (m["Hist"] - (m["MACD"] - m["Signal"])).abs().max() < 1e-12


def test_bollinger_order():
    bb = ind.bollinger(pd.Series([1, 3, 2, 5, 4, 6, 5, 7, 6, 8] * 3, dtype=float), 5).dropna()
    assert (bb["Upper"] >= bb["Mid"]).all() and (bb["Mid"] >= bb["Lower"]).all()


def test_normalize_and_volatility():
    assert ind.normalize(s(50, 100)).tolist() == [100, 200]
    assert ind.volatility(s(100)) == 0.0
