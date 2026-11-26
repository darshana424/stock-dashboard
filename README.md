# Real-Time Stock Market Dashboard

A Streamlit dashboard that tracks live stock prices and shows interactive charts and financial indicators.
Built with **Python, Pandas, Plotly, Requests and Streamlit**.

## Features
- Pick several stocks (US and Indian, e.g. `AAPL`, `RELIANCE.NS`) or type any ticker
- Candlestick chart + volume bars (Plotly, zoomable)
- Indicators: **SMA, EMA, Bollinger Bands, RSI, MACD**, volatility
- Metric cards: price, change %, day high/low, volume
- **Auto-refresh** every N seconds (no full page reload)
- **Compare** tab: all selected stocks rebased to 100
- Download data as CSV
- **Demo mode** with fake data, so it works offline or when the API is rate-limited
- Tests with pytest (indicators, API parsing/error handling with mocked requests, app smoke test)

## Run it
```bash
git clone https://github.com/<you>/stock-dashboard && cd stock-dashboard
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py          # opens http://localhost:8501
pytest                        # run the tests
```

## Project structure
```
app.py                 Streamlit UI (sidebar, tabs, metrics, auto-refresh)
dashboard/
  data.py              download (requests) + parse into pandas + demo data
  indicators.py        SMA, EMA, RSI, MACD, Bollinger, volatility
  charts.py            Plotly figures
tests/                 pytest suite
```

## How it is built, step by step (concepts)

**Step 1 - Get data with `requests` (`data.py`).**
Yahoo Finance has a public JSON endpoint: `/v8/finance/chart/<SYMBOL>?range=1d&interval=1m`. We call it with `requests.get(...)`.
Good API habits used here: always set a `timeout`, send a `User-Agent`, check the status code (404 = bad ticker, 429 = rate limited), catch `requests.RequestException`, and turn every failure into one clear `DataError`.
Note: this endpoint is unofficial and can change. For serious use, switch to a documented API (Alpha Vantage, Finnhub, Twelve Data); only `fetch_stock` needs to change.

**Step 2 - Turn JSON into a Pandas DataFrame.**
The JSON has parallel lists: `timestamp`, `open`, `high`, `low`, `close`, `volume`. We build a DataFrame indexed by time, convert UTC to the exchange's timezone, and `dropna` the empty bars (market breaks).

**Step 3 - Indicators with Pandas (`indicators.py`).**
- **SMA**: average of the last N closes (`rolling(N).mean()`). Smooths noise.
- **EMA**: like SMA but recent prices count more (`ewm`).
- **RSI** (0-100): average gains vs average losses over 14 bars. Above 70 is often "overbought", below 30 "oversold".
- **MACD**: EMA(12) - EMA(26); the "signal" is an EMA(9) of that; the histogram is their difference. Crossovers hint at momentum changes.
- **Bollinger Bands**: SMA(20) +/- 2 standard deviations. Wide bands mean high volatility.

**Step 4 - Charts with Plotly (`charts.py`).**
`make_subplots` stacks price and volume with a shared x-axis. Candlestick = Open/High/Low/Close per bar; green when close >= open. The compare chart divides each series by its first value so different-priced stocks start at 100.

**Step 5 - The Streamlit app (`app.py`).**
Streamlit re-runs the script on every widget change. Key tools: sidebar widgets for input, `st.tabs` (one per stock), `st.metric` for the cards, `st.plotly_chart` for figures.

**Step 6 - "Real-time" with `st.fragment(run_every=...)`.**
Wrapping the render function in a fragment re-runs only that part every N seconds, so charts update without the sidebar resetting. `@st.cache_data(ttl=15)` caches results for 15 seconds so we don't hit the API on every click.
"Real-time" here means polling: free sources are delayed by up to ~15 minutes on some exchanges. True streaming needs a WebSocket feed (e.g. Finnhub, Polygon).

**Step 7 - Tests.**
We never call the real internet in tests. `monkeypatch` replaces `requests.get` with a fake, so we test success, 404, 429, 500, network failure and invalid JSON. Indicators are checked on tiny hand-calculable inputs (e.g. RSI of an always-rising series must be 100). Streamlit's `AppTest` runs the whole UI headlessly in demo mode.

## Ideas to extend
Portfolio tracker with profit/loss, price alerts by email, news sentiment, candlestick pattern detection, forecasting (Prophet/LSTM), caching to SQLite, deploy free on Streamlit Community Cloud.

## Disclaimer
Educational project. Not financial advice. Data comes from a third-party source and may be delayed or inaccurate.
