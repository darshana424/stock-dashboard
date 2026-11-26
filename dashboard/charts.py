"""Plotly figures. Each function takes a DataFrame and returns a go.Figure."""
from __future__ import annotations

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from . import indicators as ind

UP, DOWN = "#26a69a", "#ef5350"


def price_chart(df, symbol, sma_window=None, ema_span=None, bollinger=False):
    """Candlestick + volume bars, with optional overlays."""
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.75, 0.25],
                        vertical_spacing=0.03)
    fig.add_trace(go.Candlestick(
        x=df.index, open=df["Open"], high=df["High"], low=df["Low"], close=df["Close"],
        increasing_line_color=UP, decreasing_line_color=DOWN, name=symbol), row=1, col=1)

    if sma_window:
        fig.add_trace(go.Scatter(x=df.index, y=ind.sma(df["Close"], sma_window),
                                 name=f"SMA {sma_window}", line=dict(width=1.5)), row=1, col=1)
    if ema_span:
        fig.add_trace(go.Scatter(x=df.index, y=ind.ema(df["Close"], ema_span),
                                 name=f"EMA {ema_span}", line=dict(width=1.5)), row=1, col=1)
    if bollinger:
        bb = ind.bollinger(df["Close"])
        for col in ("Upper", "Lower"):
            fig.add_trace(go.Scatter(x=df.index, y=bb[col], name=f"BB {col}",
                                     line=dict(width=1, dash="dot")), row=1, col=1)

    colors = [UP if c >= o else DOWN for o, c in zip(df["Open"], df["Close"])]
    fig.add_trace(go.Bar(x=df.index, y=df["Volume"], marker_color=colors, name="Volume"),
                  row=2, col=1)
    fig.update_layout(height=560, xaxis_rangeslider_visible=False, margin=dict(l=10, r=10, t=30, b=10),
                      legend=dict(orientation="h", y=1.05), template="plotly_dark")
    return fig


def rsi_chart(df, window=14):
    fig = go.Figure(go.Scatter(x=df.index, y=ind.rsi(df["Close"], window), name="RSI"))
    fig.add_hline(y=70, line_dash="dash", line_color=DOWN)
    fig.add_hline(y=30, line_dash="dash", line_color=UP)
    fig.update_layout(height=250, yaxis_range=[0, 100], margin=dict(l=10, r=10, t=30, b=10),
                      title=f"RSI ({window})", template="plotly_dark")
    return fig


def macd_chart(df):
    m = ind.macd(df["Close"])
    fig = go.Figure()
    fig.add_trace(go.Bar(x=df.index, y=m["Hist"], name="Histogram",
                         marker_color=[UP if v >= 0 else DOWN for v in m["Hist"].fillna(0)]))
    fig.add_trace(go.Scatter(x=df.index, y=m["MACD"], name="MACD"))
    fig.add_trace(go.Scatter(x=df.index, y=m["Signal"], name="Signal"))
    fig.update_layout(height=250, margin=dict(l=10, r=10, t=30, b=10), title="MACD (12, 26, 9)",
                      template="plotly_dark")
    return fig


def compare_chart(frames: dict):
    """Overlay several stocks, each rebased to 100."""
    fig = go.Figure()
    for symbol, df in frames.items():
        fig.add_trace(go.Scatter(x=df.index, y=ind.normalize(df["Close"]), name=symbol))
    fig.update_layout(height=420, title="Relative performance (start = 100)",
                      margin=dict(l=10, r=10, t=40, b=10), template="plotly_dark")
    return fig
