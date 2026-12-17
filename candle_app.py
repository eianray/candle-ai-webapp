#!/usr/bin/env python3
"""
CandleAI App – Interactive web app to read financial candlesticks.

Run with: streamlit run candle_app.py

Dependencies: streamlit, yfinance, pandas, numpy, ta-patterns, plotly
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from candle_ai import CandleAI
import traceback

st.set_page_config(
    page_title="CandleAI – Financial Candle Reader",
    page_icon="📊",
    layout="wide",
)

st.title("📊 CandleAI")
st.markdown("**AI that reads financial candlesticks.** Enter a ticker, choose timeframe, and get a pattern-aware reading with chart.")

# Sidebar controls
with st.sidebar:
    st.header("Query Parameters")
    ticker = st.text_input("Ticker", value="TSLA", help="e.g. TSLA, BTC-USD, MSTR, AAPL").upper().strip()
    period = st.selectbox(
        "Period",
        ["1mo", "3mo", "6mo", "1y", "2y", "5y", "max"],
        index=2,
    )
    interval = st.selectbox(
        "Interval",
        ["1d", "1h", "4h", "1wk", "1mo"],
        index=0,
    )
    lookback = st.slider("Pattern lookback (bars)", 3, 15, 5)
    analyze_btn = st.button("🔍 Analyze Candles", type="primary", use_container_width=True)

    st.markdown("---")
    st.caption("Powered by yfinance + ta-patterns. Not financial advice.")

# Main area
if "last_result" not in st.session_state:
    st.session_state.last_result = None
    st.session_state.last_df = None
    st.session_state.last_ticker = None

if analyze_btn or st.session_state.last_result:
    if analyze_btn:
        if not ticker:
            st.error("Please enter a ticker.")
        else:
            with st.spinner(f"Fetching and analyzing {ticker}..."):
                try:
                    ai = CandleAI(ticker, period=period, interval=interval)
                    ai.fetch()
                    ai.analyze()
                    reading = ai.read(lookback=lookback)
                    st.session_state.last_result = reading
                    st.session_state.last_df = ai.df.copy()
                    st.session_state.last_ticker = ticker
                    st.session_state.ai = ai
                except Exception as e:
                    st.error(f"Error analyzing {ticker}: {e}")
                    st.code(traceback.format_exc())
                    st.session_state.last_result = None

    if st.session_state.last_result and st.session_state.last_df is not None:
        df = st.session_state.last_df
        ticker_display = st.session_state.last_ticker

        # Metrics row
        col1, col2, col3, col4 = st.columns(4)
        last_close = df["Close"].iloc[-1]
        prev_close = df["Close"].iloc[-2] if len(df) > 1 else last_close
        change = last_close - prev_close
        change_pct = (change / prev_close * 100) if prev_close else 0

        col1.metric("Last Close", f"${last_close:,.2f}", f"{change_pct:+.2f}%")
        col2.metric("Bars Loaded", len(df))
        col3.metric("High (period)", f"${df['High'].max():,.2f}")
        col4.metric("Low (period)", f"${df['Low'].min():,.2f}")

        # Chart
        st.subheader(f"{ticker_display} Candlestick Chart")
        fig = make_subplots(
            rows=2, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.03,
            row_heights=[0.7, 0.3],
            subplot_titles=("", "Volume"),
        )

        fig.add_trace(
            go.Candlestick(
                x=df.index,
                open=df["Open"],
                high=df["High"],
                low=df["Low"],
                close=df["Close"],
                name="OHLC",
                increasing_line_color="#26a69a",
                decreasing_line_color="#ef5350",
            ),
            row=1, col=1,
        )

        if "SMA20" in df.columns:
            fig.add_trace(
                go.Scatter(x=df.index, y=df["SMA20"], name="SMA 20", line=dict(color="orange", width=1)),
                row=1, col=1,
            )
        if "SMA50" in df.columns:
            fig.add_trace(
                go.Scatter(x=df.index, y=df["SMA50"], name="SMA 50", line=dict(color="blue", width=1)),
                row=1, col=1,
            )

        colors = ["#26a69a" if c >= o else "#ef5350" for o, c in zip(df["Open"], df["Close"])]
        fig.add_trace(
            go.Bar(x=df.index, y=df["Volume"], name="Volume", marker_color=colors, opacity=0.7),
            row=2, col=1,
        )

        fig.update_layout(
            height=600,
            xaxis_rangeslider_visible=False,
            template="plotly_dark",
            showlegend=True,
            margin=dict(l=0, r=0, t=30, b=0),
        )
        fig.update_xaxes(title_text="Date", row=2, col=1)
        fig.update_yaxes(title_text="Price", row=1, col=1)
        fig.update_yaxes(title_text="Volume", row=2, col=1)

        st.plotly_chart(fig, use_container_width=True)

        # Reading
        st.subheader("Candle Reading")
        st.markdown(st.session_state.last_result)

        # Optional freeform query
        st.subheader("Ask about this chart")
        query = st.text_input(
            "Freeform question (e.g. 'Is this a reversal?', 'What would confirm a bounce?')",
            placeholder="Type a question about the current candles...",
            key="query_input",
        )
        if query:
            st.info(
                f"**Context-aware suggestion:**\n\n"
                f"You asked: *{query}*\n\n"
                f"Feed the reading above + this question into Grok, Claude, or your Candle Reader bot for a deeper answer. "
                f"Example prompt:\n\n"
                f"> Given this candle analysis for {ticker_display}:\n\n"
                f"> {st.session_state.last_result[:500]}...\n\n"
                f"> Question: {query}\n\n"
                f"> Provide a probabilistic technical view with confirmation criteria."
            )

        with st.expander("Recent OHLC data"):
            st.dataframe(df.tail(15).round(2), use_container_width=True)

else:
    st.info("👈 Enter a ticker in the sidebar and click **Analyze Candles** to get started.")
    st.markdown("""
    **Examples to try:**
    - `TSLA` — Tesla daily
    - `BTC-USD` — Bitcoin
    - `MSTR` — MicroStrategy
    - `AAPL` — Apple
    - `SPY` — S&P 500 ETF
    """)

st.markdown("---")
st.caption("CandleAI • Pattern detection is probabilistic and not financial advice. Always do your own research and manage risk.")
