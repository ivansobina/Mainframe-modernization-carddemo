# Stock Tracker

A Streamlit-based stock tracking application that connects live to Yahoo Finance.

## Features

- **Live Market Data** – Real-time stock prices and metrics from Yahoo Finance
- **Interactive Charts** – Line, Candlestick, and Area charts powered by Plotly
- **Moving Averages** – Configurable short and long moving average overlays
- **Volume Display** – Optional volume bar chart beneath the price chart
- **Multi-Stock Comparison** – Track and compare multiple stocks side by side
- **Normalized Performance** – Compare relative returns across tickers
- **Key Statistics** – Market cap, P/E ratio, EPS, dividend yield, 52-week range, and more
- **CSV Export** – Download raw historical data for any ticker

## Quick Start

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app will open at `http://localhost:8501`.

## Usage

1. Enter one or more comma-separated ticker symbols in the sidebar (e.g. `AAPL, MSFT, GOOGL`).
2. Select a time period (1 Day to Max).
3. Choose a chart type and toggle volume / moving average overlays.
4. Explore individual stock tabs, key statistics, and raw data downloads.
