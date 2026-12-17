# CandleAI Web App

Interactive web app that reads financial candlesticks.

## Local Run

```bash
pip install -r requirements.txt
streamlit run candle_app.py
```

## Deploy to Streamlit Community Cloud (recommended for permanent URL)

1. This repo is already public.
2. Go to [https://share.streamlit.io](https://share.streamlit.io)
3. Sign in with GitHub.
4. Click **Create app**.
5. Select this repository (`eianray/candle-ai-webapp`), branch `main`, main file `candle_app.py`.
6. Deploy.

You'll get a permanent URL like `https://candle-ai-webapp.streamlit.app` that works from any device (including phone).

## Features

- Any ticker (stocks, crypto)
- Period & interval selection
- Natural-language candle reading + pattern detection
- Interactive Plotly candlestick chart with SMAs and volume
- Freeform query box

Not financial advice.
