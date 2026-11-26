"""Real-Time Stock Market Dashboard  -  run with:  streamlit run app.py"""
from datetime import datetime

import streamlit as st

from dashboard import charts, indicators as ind
from dashboard.data import (PERIODS, DataError, fetch_stock, generate_demo_data,
                            quote_summary)

st.set_page_config(page_title="Stock Dashboard", page_icon="📈", layout="wide")

DEFAULTS = ["AAPL", "MSFT", "TSLA", "RELIANCE.NS", "TCS.NS"]


@st.cache_data(ttl=15, show_spinner=False)   # cache so we don't hammer the API on every rerun
def load(symbol: str, range_: str, interval: str, demo: bool):
    if demo:
        return generate_demo_data(symbol)
    return fetch_stock(symbol, range_, interval)


# ---------------- Sidebar controls ----------------
st.sidebar.title("📈 Controls")
picked = st.sidebar.multiselect("Stocks", DEFAULTS, default=["AAPL", "MSFT"])
custom = st.sidebar.text_input("Add ticker (e.g. NVDA, INFY.NS)")
symbols = list(dict.fromkeys(picked + ([custom.strip().upper()] if custom.strip() else [])))

period_label = st.sidebar.selectbox("Period", list(PERIODS), index=0)
range_, interval = PERIODS[period_label]
refresh = st.sidebar.slider("Auto-refresh (seconds, 0 = off)", 0, 120, 30, step=5)
demo = st.sidebar.toggle("Demo mode (offline fake data)", value=False)

st.sidebar.subheader("Indicators")
use_sma = st.sidebar.checkbox("SMA", True)
sma_w = st.sidebar.number_input("SMA window", 2, 200, 20) if use_sma else None
use_ema = st.sidebar.checkbox("EMA", False)
ema_s = st.sidebar.number_input("EMA span", 2, 200, 50) if use_ema else None
use_bb = st.sidebar.checkbox("Bollinger Bands", False)
use_rsi = st.sidebar.checkbox("RSI", True)
use_macd = st.sidebar.checkbox("MACD", True)


def render():
    """Everything inside here re-runs every `refresh` seconds (st.fragment)."""
    st.caption(f"Last updated: {datetime.now():%H:%M:%S}"
               + ("  |  DEMO DATA" if demo else "  |  data may be delayed ~15 min for some exchanges"))
    frames = {}
    tabs = st.tabs(symbols + (["Compare"] if len(symbols) > 1 else []))

    for tab, symbol in zip(tabs, symbols):
        with tab:
            try:
                df, meta = load(symbol, range_, interval, demo)
            except DataError as exc:
                st.error(f"{symbol}: {exc}")
                continue
            frames[symbol] = df
            q = quote_summary(df, meta)

            st.subheader(f"{symbol}  -  {q['name']}")
            c1, c2, c3, c4, c5 = st.columns(5)
            c1.metric("Price", f"{q['price']:,.2f} {q['currency']}",
                      f"{q['change']:+.2f} ({q['pct']:+.2f}%)")
            c2.metric("High", f"{q['high']:,.2f}")
            c3.metric("Low", f"{q['low']:,.2f}")
            c4.metric("Volume", f"{q['volume']:,}")
            c5.metric("Volatility/bar", f"{ind.volatility(df['Close']):.3f}%")

            st.plotly_chart(charts.price_chart(df, symbol, sma_w, ema_s, use_bb),
                            use_container_width=True, key=f"p-{symbol}")
            if use_rsi:
                st.plotly_chart(charts.rsi_chart(df), use_container_width=True, key=f"r-{symbol}")
            if use_macd:
                st.plotly_chart(charts.macd_chart(df), use_container_width=True, key=f"m-{symbol}")
            with st.expander("Raw data"):
                st.dataframe(df.tail(100), use_container_width=True)
                st.download_button("Download CSV", df.to_csv().encode(), f"{symbol}.csv",
                                   key=f"d-{symbol}")

    if len(symbols) > 1 and len(frames) > 1:
        with tabs[-1]:
            st.plotly_chart(charts.compare_chart(frames), use_container_width=True, key="cmp")


st.title("Real-Time Stock Market Dashboard")
if not symbols:
    st.info("Pick at least one stock in the sidebar.")
else:
    st.fragment(run_every=refresh or None)(render)()
    st.caption("Educational project. Not financial advice.")
