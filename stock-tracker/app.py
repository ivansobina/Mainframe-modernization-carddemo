"""
Streamlit Stock Tracking App
Connects live to Yahoo Finance for real-time stock data.
"""

import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
import pandas as pd

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Stock Tracker",
    page_icon="📈",
    layout="wide",
)

st.title("📈 Stock Tracker")
st.markdown("Live market data powered by **Yahoo Finance**")

# ---------------------------------------------------------------------------
# Sidebar – inputs
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Settings")

    default_tickers = "AAPL, MSFT, GOOGL, AMZN, TSLA"
    tickers_input = st.text_input(
        "Enter stock ticker(s) (comma-separated)",
        value=default_tickers,
        help="e.g. AAPL, MSFT, GOOGL",
    )

    period_options = {
        "1 Day": "1d",
        "5 Days": "5d",
        "1 Month": "1mo",
        "3 Months": "3mo",
        "6 Months": "6mo",
        "1 Year": "1y",
        "2 Years": "2y",
        "5 Years": "5y",
        "Max": "max",
    }
    selected_period_label = st.selectbox(
        "Time Period", list(period_options.keys()), index=4
    )
    period = period_options[selected_period_label]

    chart_type = st.selectbox("Chart Type", ["Line", "Candlestick", "Area"])

    show_volume = st.checkbox("Show Volume", value=True)
    show_moving_avg = st.checkbox("Show Moving Averages", value=True)

    if show_moving_avg:
        ma_short = st.number_input("Short MA Window", min_value=2, max_value=100, value=20)
        ma_long = st.number_input("Long MA Window", min_value=5, max_value=200, value=50)

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

@st.cache_data(ttl=300)  # cache for 5 minutes
def fetch_stock_data(ticker: str, period: str) -> pd.DataFrame:
    """Download historical data from Yahoo Finance."""
    stock = yf.Ticker(ticker)
    df = stock.history(period=period)
    return df


@st.cache_data(ttl=300)
def fetch_stock_info(ticker: str) -> dict:
    """Return company info dict from Yahoo Finance."""
    stock = yf.Ticker(ticker)
    try:
        info = stock.info
    except Exception:
        info = {}
    return info


def build_price_chart(
    df: pd.DataFrame,
    ticker: str,
    chart_type: str,
    show_volume: bool,
    show_ma: bool,
    ma_short: int = 20,
    ma_long: int = 50,
) -> go.Figure:
    """Build an interactive Plotly chart."""
    fig = go.Figure()

    if chart_type == "Candlestick":
        fig.add_trace(
            go.Candlestick(
                x=df.index,
                open=df["Open"],
                high=df["High"],
                low=df["Low"],
                close=df["Close"],
                name=ticker,
            )
        )
    elif chart_type == "Area":
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df["Close"],
                fill="tozeroy",
                name=ticker,
                line=dict(color="#636EFA"),
            )
        )
    else:  # Line
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df["Close"],
                mode="lines",
                name=ticker,
                line=dict(color="#636EFA", width=2),
            )
        )

    if show_ma and len(df) > ma_long:
        df[f"MA{ma_short}"] = df["Close"].rolling(window=ma_short).mean()
        df[f"MA{ma_long}"] = df["Close"].rolling(window=ma_long).mean()
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df[f"MA{ma_short}"],
                mode="lines",
                name=f"{ma_short}-day MA",
                line=dict(color="#EF553B", width=1, dash="dash"),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=df.index,
                y=df[f"MA{ma_long}"],
                mode="lines",
                name=f"{ma_long}-day MA",
                line=dict(color="#00CC96", width=1, dash="dash"),
            )
        )

    fig.update_layout(
        title=f"{ticker} – {chart_type} Chart",
        xaxis_title="Date",
        yaxis_title="Price (USD)",
        template="plotly_dark",
        height=500,
        xaxis_rangeslider_visible=False,
    )

    if show_volume and "Volume" in df.columns:
        fig = go.Figure(
            data=fig.data,
            layout=fig.layout,
        )
        # Build a secondary y-axis volume subplot using make_subplots-style approach
        from plotly.subplots import make_subplots

        subfig = make_subplots(
            rows=2,
            cols=1,
            shared_xaxes=True,
            vertical_spacing=0.03,
            row_heights=[0.75, 0.25],
        )
        for trace in fig.data:
            subfig.add_trace(trace, row=1, col=1)
        subfig.add_trace(
            go.Bar(
                x=df.index,
                y=df["Volume"],
                name="Volume",
                marker_color="rgba(99,110,250,0.4)",
            ),
            row=2,
            col=1,
        )
        subfig.update_layout(
            title=fig.layout.title,
            template="plotly_dark",
            height=600,
            showlegend=True,
            xaxis_rangeslider_visible=False,
        )
        subfig.update_yaxes(title_text="Price (USD)", row=1, col=1)
        subfig.update_yaxes(title_text="Volume", row=2, col=1)
        return subfig

    return fig


def format_large_number(n) -> str:
    """Format large numbers with B/M/K suffix."""
    if n is None:
        return "N/A"
    try:
        n = float(n)
    except (ValueError, TypeError):
        return "N/A"
    if abs(n) >= 1_000_000_000:
        return f"${n / 1_000_000_000:.2f}B"
    if abs(n) >= 1_000_000:
        return f"${n / 1_000_000:.2f}M"
    if abs(n) >= 1_000:
        return f"${n / 1_000:.2f}K"
    return f"${n:.2f}"


# ---------------------------------------------------------------------------
# Main content
# ---------------------------------------------------------------------------
tickers = [t.strip().upper() for t in tickers_input.split(",") if t.strip()]

if not tickers:
    st.warning("Please enter at least one ticker symbol.")
    st.stop()

# --- Quick overview cards ------------------------------------------------
st.subheader("Market Overview")
cols = st.columns(min(len(tickers), 5))

overview_data = []
for idx, ticker in enumerate(tickers):
    info = fetch_stock_info(ticker)
    current_price = info.get("currentPrice") or info.get("regularMarketPrice")
    previous_close = info.get("previousClose") or info.get("regularMarketPreviousClose")
    name = info.get("shortName", ticker)

    if current_price and previous_close:
        change = current_price - previous_close
        change_pct = (change / previous_close) * 100
    else:
        change = None
        change_pct = None

    col = cols[idx % len(cols)]
    with col:
        st.metric(
            label=f"{ticker}" + (f" ({name})" if name != ticker else ""),
            value=f"${current_price:.2f}" if current_price else "N/A",
            delta=f"{change_pct:.2f}%" if change_pct is not None else None,
        )

    overview_data.append(
        {
            "Ticker": ticker,
            "Name": name,
            "Price": current_price,
            "Change": change,
            "Change %": change_pct,
            "Market Cap": info.get("marketCap"),
            "Volume": info.get("volume"),
            "52W High": info.get("fiftyTwoWeekHigh"),
            "52W Low": info.get("fiftyTwoWeekLow"),
        }
    )

# --- Comparison table ----------------------------------------------------
st.subheader("Comparison Table")
compare_df = pd.DataFrame(overview_data)
if "Market Cap" in compare_df.columns:
    compare_df["Market Cap"] = compare_df["Market Cap"].apply(format_large_number)
if "Price" in compare_df.columns:
    compare_df["Price"] = compare_df["Price"].apply(
        lambda x: f"${x:.2f}" if x else "N/A"
    )
if "Change" in compare_df.columns:
    compare_df["Change"] = compare_df["Change"].apply(
        lambda x: f"${x:+.2f}" if x is not None else "N/A"
    )
if "Change %" in compare_df.columns:
    compare_df["Change %"] = compare_df["Change %"].apply(
        lambda x: f"{x:+.2f}%" if x is not None else "N/A"
    )
st.dataframe(compare_df, width="stretch", hide_index=True)

# --- Individual stock charts & details -----------------------------------
st.subheader("Stock Charts")

tabs = st.tabs(tickers)
for tab, ticker in zip(tabs, tickers):
    with tab:
        df = fetch_stock_data(ticker, period)
        if df.empty:
            st.error(f"No data found for **{ticker}**. Check the ticker symbol.")
            continue

        ma_s = ma_short if show_moving_avg else 20
        ma_l = ma_long if show_moving_avg else 50

        chart = build_price_chart(
            df.copy(),
            ticker,
            chart_type,
            show_volume,
            show_moving_avg,
            ma_s,
            ma_l,
        )
        st.plotly_chart(chart, width="stretch")

        # Key stats
        info = fetch_stock_info(ticker)
        with st.expander(f"📊 {ticker} – Key Statistics", expanded=False):
            stat_cols = st.columns(4)
            stats = [
                ("Market Cap", format_large_number(info.get("marketCap"))),
                ("P/E Ratio", f"{info.get('trailingPE', 'N/A')}"),
                ("EPS", f"${info.get('trailingEps', 'N/A')}"),
                ("Dividend Yield", f"{(info.get('dividendYield') or 0) * 100:.2f}%"),
                ("52-Week High", f"${info.get('fiftyTwoWeekHigh', 'N/A')}"),
                ("52-Week Low", f"${info.get('fiftyTwoWeekLow', 'N/A')}"),
                ("Avg Volume", f"{info.get('averageVolume', 'N/A'):,}" if info.get("averageVolume") else "N/A"),
                ("Beta", f"{info.get('beta', 'N/A')}"),
            ]
            for i, (label, value) in enumerate(stats):
                stat_cols[i % 4].metric(label, value)

        # Raw data download
        with st.expander(f"📥 {ticker} – Raw Data", expanded=False):
            st.dataframe(df.tail(50), width="stretch")
            csv = df.to_csv()
            st.download_button(
                label=f"Download {ticker} CSV",
                data=csv,
                file_name=f"{ticker}_{period}_data.csv",
                mime="text/csv",
            )

# --- Normalized performance comparison -----------------------------------
if len(tickers) > 1:
    st.subheader("Normalized Performance Comparison")
    perf_fig = go.Figure()
    for ticker in tickers:
        df = fetch_stock_data(ticker, period)
        if df.empty or len(df) < 2:
            continue
        normalized = (df["Close"] / df["Close"].iloc[0] - 1) * 100
        perf_fig.add_trace(
            go.Scatter(x=df.index, y=normalized, mode="lines", name=ticker)
        )
    perf_fig.update_layout(
        title="Relative Performance (%)",
        xaxis_title="Date",
        yaxis_title="Return (%)",
        template="plotly_dark",
        height=450,
    )
    st.plotly_chart(perf_fig, width="stretch")

# ---------------------------------------------------------------------------
st.markdown("---")
st.caption("Data sourced from Yahoo Finance via yfinance. Prices may be delayed.")
