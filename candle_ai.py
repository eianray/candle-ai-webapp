#!/usr/bin/env python3
"""
CandleAI – AI that reads financial candlesticks.

Fetches OHLCV data, detects candlestick patterns using ta-patterns,
computes basic context (trend, volume), and generates a natural-language
reading of recent price action plus pattern signals.

Dependencies: yfinance, pandas, numpy, ta-patterns
Install: pip install yfinance ta-patterns pandas numpy
"""

import yfinance as yf
import pandas as pd
import numpy as np
import ta_patterns as tap
from datetime import datetime, timezone
from typing import Optional, Dict, List, Tuple

class CandleAI:
    """
    Reads financial candles: pattern detection + contextual interpretation.
    """

    def __init__(self, ticker: str, period: str = "6mo", interval: str = "1d"):
        self.ticker = ticker.upper()
        self.period = period
        self.interval = interval
        self.df: Optional[pd.DataFrame] = None
        self.signals: Optional[Dict] = None
        self.score: Optional[np.ndarray] = None

    def fetch(self) -> pd.DataFrame:
        """Download and clean OHLCV data."""
        raw = yf.download(
            self.ticker,
            period=self.period,
            interval=self.interval,
            progress=False,
            auto_adjust=True,
        )
        if raw.empty:
            raise ValueError(f"No data returned for {self.ticker}")

        # Flatten MultiIndex if present
        if isinstance(raw.columns, pd.MultiIndex):
            raw.columns = raw.columns.droplevel(1)

        self.df = raw[["Open", "High", "Low", "Close", "Volume"]].dropna()
        return self.df

    def analyze(self) -> Dict:
        """Run pattern scan and compute context."""
        if self.df is None:
            self.fetch()

        o, h, l, c, v = (
            self.df["Open"].values,
            self.df["High"].values,
            self.df["Low"].values,
            self.df["Close"].values,
            self.df["Volume"].values,
        )

        # Full pattern scan (106 candlestick + chart patterns)
        self.signals = tap.scan_all_patterns(o, h, l, c, v=v)
        self.score = tap.net_score_all(o, h, l, c, v=v)

        # Basic context indicators
        self.df["SMA20"] = self.df["Close"].rolling(20).mean()
        self.df["SMA50"] = self.df["Close"].rolling(50).mean()
        self.df["VolSMA20"] = self.df["Volume"].rolling(20).mean()
        self.df["Body"] = abs(self.df["Close"] - self.df["Open"])
        self.df["Range"] = self.df["High"] - self.df["Low"]
        self.df["UpperWick"] = self.df["High"] - self.df[["Open", "Close"]].max(axis=1)
        self.df["LowerWick"] = self.df[["Open", "Close"]].min(axis=1) - self.df["Low"]

        return {
            "ticker": self.ticker,
            "bars": len(self.df),
            "last_close": float(self.df["Close"].iloc[-1]),
            "last_date": str(self.df.index[-1].date()),
            "net_score_last": int(self.score[-1]) if len(self.score) else 0,
        }

    def recent_patterns(self, lookback: int = 5) -> List[Dict]:
        """Return non-zero patterns in the last N bars."""
        if self.signals is None:
            self.analyze()

        results = []
        dates = self.df.index[-lookback:]
        for name, arr in self.signals.items():
            recent = arr[-lookback:]
            for i, val in enumerate(recent):
                if val != 0:
                    results.append(
                        {
                            "date": str(dates[i].date()),
                            "pattern": name,
                            "signal": int(val),
                            "direction": "bullish" if val > 0 else "bearish",
                        }
                    )
        results.sort(key=lambda x: x["date"], reverse=True)
        return results

    def read(self, lookback: int = 5) -> str:
        if self.df is None or self.score is None:
            self.analyze()

        last = self.df.iloc[-1]
        close = last["Close"]
        sma20 = last["SMA20"]
        sma50 = last["SMA50"]
        vol_ratio = last["Volume"] / last["VolSMA20"] if last["VolSMA20"] > 0 else 1.0

        if pd.notna(sma20) and pd.notna(sma50):
            if close > sma20 > sma50:
                trend = "strong uptrend (price above both 20- and 50-day SMAs)"
            elif close > sma20:
                trend = "short-term uptrend (price above 20-day SMA)"
            elif close < sma20 < sma50:
                trend = "strong downtrend (price below both 20- and 50-day SMAs)"
            elif close < sma20:
                trend = "short-term downtrend (price below 20-day SMA)"
            else:
                trend = "mixed / consolidating"
        else:
            trend = "insufficient data for trend"

        body = last["Body"]
        rng = last["Range"] if last["Range"] > 0 else 1
        body_pct = body / rng
        color = "green (bullish)" if last["Close"] > last["Open"] else "red (bearish)"

        if body_pct < 0.15:
            candle_type = "Doji-like (indecision)"
        elif body_pct > 0.7:
            candle_type = "strong Marubozu-like body"
        else:
            candle_type = "normal body"

        score = int(self.score[-1])
        if score >= 5:
            bias = "strongly bullish pattern confluence"
        elif score > 0:
            bias = "mildly bullish pattern confluence"
        elif score <= -5:
            bias = "strongly bearish pattern confluence"
        elif score < 0:
            bias = "mildly bearish pattern confluence"
        else:
            bias = "neutral / no clear pattern bias"

        patterns = self.recent_patterns(lookback)
        if patterns:
            unique = {}
            for p in patterns:
                if p["pattern"] not in unique:
                    unique[p["pattern"]] = p
            pattern_list = [f"{p['pattern'].replace('_', ' ').title()} ({p['direction']}) on {p['date']}" for p in list(unique.values())[:6]]
            pattern_text = "Recent patterns detected: " + "; ".join(pattern_list) + "."
        else:
            pattern_text = "No strong named patterns in the most recent bars."

        reading = f"""
📊 CandleAI Reading for {self.ticker} (as of {self.df.index[-1].date()})

Last Close: ${close:,.2f}
Trend Context: {trend}
Volume: {'above' if vol_ratio > 1.2 else 'below' if vol_ratio < 0.8 else 'near'} average (ratio {vol_ratio:.2f}x)
Last Candle: {color}, {candle_type} (body {body_pct:.0%} of range)

Pattern Bias (net score {score}): {bias}

{pattern_text}

Interpretation:
"""

        if score > 3 and "uptrend" in trend:
            reading += "Bullish patterns aligning with the prevailing uptrend. Continuation likely if volume supports."
        elif score > 3 and "downtrend" in trend:
            reading += "Bullish reversal patterns appearing in a downtrend. Watch for confirmation (higher close + volume) before treating as a bottom."
        elif score < -3 and "downtrend" in trend:
            reading += "Bearish patterns reinforcing the downtrend. Downside pressure remains elevated."
        elif score < -3 and "uptrend" in trend:
            reading += "Bearish reversal signals in an uptrend. Potential topping action — confirmation needed."
        else:
            reading += "Mixed or neutral signals. Prefer waiting for clearer structure or confluence with other indicators (RSI, key levels, volume profile)."

        reading += f"""

---
Note: Pattern recognition is probabilistic. Always combine with higher-timeframe structure, risk management, and your own analysis. This is not financial advice.
Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}
"""
        return reading.strip()


def main():
    import argparse

    parser = argparse.ArgumentParser(description="CandleAI – Read financial candlesticks")
    parser.add_argument("ticker", help="Ticker symbol (e.g. TSLA, BTC-USD, MSTR)")
    parser.add_argument("--period", default="6mo", help="yfinance period (default: 6mo)")
    parser.add_argument("--interval", default="1d", help="yfinance interval (default: 1d)")
    parser.add_argument("--lookback", type=int, default=5, help="Bars to examine for patterns")
    args = parser.parse_args()

    ai = CandleAI(args.ticker, period=args.period, interval=args.interval)
    ai.fetch()
    ai.analyze()
    print(ai.read(lookback=args.lookback))


if __name__ == "__main__":
    main()
