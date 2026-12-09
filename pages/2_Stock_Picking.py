import plotly.graph_objects as go
import streamlit as st

from utils.market_data import LIVE_SOURCE, catalog, stock_history
from utils.styles_utils import apply_styles

st.set_page_config(page_title="Stock Picking", layout="wide")
apply_styles()
st.title("Stock picking")
st.write("Choose stocks for your watchlist. Use the watchlist when building your portfolio.")

data = catalog()
indices = st.multiselect("Filter by index", data["Ind"].dropna().unique())
if indices:
    data = data[data["Ind"].isin(indices)]
companies = data.drop_duplicates("Ticker").set_index("Ticker")["Company"]
ticker = st.selectbox("Company", companies.index, format_func=lambda item: f"{companies[item]} · {item}")
watchlist = st.session_state.setdefault("watchlist", [])
if ticker in watchlist:
    if st.button("Remove from watchlist"):
        watchlist.remove(ticker)
        st.rerun()
elif st.button("Add to watchlist", type="primary"):
    watchlist.append(ticker)
    st.rerun()

st.caption("Watchlist · " + (", ".join(watchlist) if watchlist else "No stocks selected"))
st.page_link("pages/3_Portfolio_Visualizer.py", label="Build your portfolio")

period = st.selectbox("Price history", ["1mo", "3mo", "6mo", "1y", "2y", "5y", "max"], index=3)
if st.button("Load market profile"):
    try:
        with st.spinner("Loading market data…"):
            history, meta, info = stock_history(ticker, period)
    except Exception:
        st.error("Market data could not be loaded. Check the connection or try again later.")
        st.stop()
    st.subheader(meta["company"] or companies[ticker])
    start, end = history.index[[0, -1]].strftime("%Y-%m-%d")
    st.caption(f'{LIVE_SOURCE} · {start} to {end} · {meta["sector"]}')
    ratios = (
        ("P/E ratio", "trailingPE", "Share price divided by earnings per share."),
        ("PEG ratio", "pegRatio", "P/E ratio relative to earnings growth."),
        ("Debt to equity", "debtToEquity", "Reported debt relative to shareholder equity, in percent."),
        ("Return on equity", "returnOnEquity", "Profit relative to shareholder equity."),
    )
    for column, (label, key, help_text) in zip(st.columns(len(ratios)), ratios):
        value = info.get(key)
        formatted = "Unavailable"
        if isinstance(value, (int, float)):
            formatted = f"{value:.2%}" if key == "returnOnEquity" else f"{value:.2f}"
        column.metric(label, formatted, help=help_text)
    figure = go.Figure(go.Candlestick(
        x=history.index, open=history["Open"], high=history["High"],
        low=history["Low"], close=history["Close"], name=ticker,
    ))
    figure.update_layout(xaxis_title="Date", yaxis_title=f'Adjusted price ({meta["currency"] or "quote units"})')
    st.plotly_chart(figure)
    if info.get("longBusinessSummary"):
        st.write(info["longBusinessSummary"])
