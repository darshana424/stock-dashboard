import pytest
import requests

from dashboard import data

GOOD = {"chart": {"error": None, "result": [{
    "meta": {"currency": "USD", "longName": "Apple Inc.", "chartPreviousClose": 100.0,
             "exchangeTimezoneName": "America/New_York"},
    "timestamp": [1700000000, 1700000060, 1700000120],
    "indicators": {"quote": [{"open": [100, 101, None], "high": [102, 103, None],
                              "low": [99, 100, None], "close": [101, 102, None],
                              "volume": [10, 20, None]}]}}]}}


class Resp:
    def __init__(self, status=200, payload=None):
        self.status_code, self._p = status, payload

    def json(self):
        if self._p is None:
            raise ValueError
        return self._p


def test_parse_drops_missing_and_localises():
    df, meta = data.parse_chart_json(GOOD)
    assert len(df) == 2 and str(df.index.tz) == "America/New_York"
    q = data.quote_summary(df, meta)
    assert q["price"] == 102 and q["change"] == 2 and q["pct"] == pytest.approx(2.0)
    assert q["name"] == "Apple Inc."


def test_parse_api_error():
    with pytest.raises(data.DataError):
        data.parse_chart_json({"chart": {"error": {"description": "Not Found"}, "result": None}})


def test_fetch_ok(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda *a, **k: Resp(200, GOOD))
    df, _ = data.fetch_stock("aapl")
    assert not df.empty


@pytest.mark.parametrize("status", [404, 429, 500])
def test_fetch_http_errors(monkeypatch, status):
    monkeypatch.setattr(requests, "get", lambda *a, **k: Resp(status))
    with pytest.raises(data.DataError):
        data.fetch_stock("AAPL")


def test_fetch_network_error(monkeypatch):
    def boom(*a, **k):
        raise requests.ConnectionError("down")
    monkeypatch.setattr(requests, "get", boom)
    with pytest.raises(data.DataError):
        data.fetch_stock("AAPL")


def test_fetch_bad_json(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda *a, **k: Resp(200, None))
    with pytest.raises(data.DataError):
        data.fetch_stock("AAPL")


def test_demo_data_valid():
    df, meta = data.generate_demo_data("TEST", 100, seed=1)
    assert len(df) == 100 and (df["High"] >= df["Low"]).all()
    assert data.quote_summary(df, meta)["price"] > 0
