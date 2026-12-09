import pandas as pd
import streamlit as st

from utils.graph_utils import plot_performance, plot_pie
from utils.market_data import DEMO_WEIGHTS, catalog
from utils.optimizer_utils import METRIC_METHOD, VALUE_METHOD
from utils.portfolio_state import (
    active_portfolio, describe_history, describe_rate, load_demo, save_portfolio, sector_weights,
    show_metrics,
)
from utils.styles_utils import apply_styles

st.set_page_config(page_title="Build and Analyse", layout="wide")
apply_styles()
st.title("Build and analyse")

if st.button("Load demo portfolio"):
    load_demo()
    st.session_state.pop("build_source", None)
    st.session_state.pop("build_tickers_demo", None)
    st.rerun()

portfolio = active_portfolio()
source = st.radio("Data source", ["Market data", "Synthetic demo"],
                  index=int(bool(portfolio and portfolio["demo"])), horizontal=True, key="build_source")
demo = source == "Synthetic demo"
with st.expander("Portfolio settings", expanded=portfolio is None):
    watchlist = st.session_state.get("watchlist", [])
    saved = portfolio if portfolio and portfolio["demo"] == demo else None
    legacy = st.session_state.get("portfolio")
    legacy_tickers = (
        legacy["Ticker"].tolist() if not demo and isinstance(legacy, pd.DataFrame) and "Ticker" in legacy else []
    )
    if demo:
        names = {}
        base = list(DEMO_WEIGHTS)
    else:
        stock_list = catalog()
        indices = st.multiselect("Filter catalogue by index", stock_list["Ind"].dropna().unique())
        filtered = stock_list[stock_list["Ind"].isin(indices)] if indices else stock_list
        names = stock_list.drop_duplicates("Ticker").set_index("Ticker")["Company"].to_dict()
        base = list(dict.fromkeys([*watchlist, *legacy_tickers, *filtered["Ticker"]]))
        if watchlist:
            st.caption("Watchlist ? " + ", ".join(watchlist))
    initial = saved["weights"].index.tolist() if saved else (list(DEMO_WEIGHTS) if demo else watchlist or legacy_tickers)
    ticker_key = "build_tickers_demo" if demo else "build_tickers_market"
    entries = st.multiselect(
        "Tickers", list(dict.fromkeys([*initial, *base])), default=initial, key=ticker_key,
        format_func=lambda ticker: f"{ticker} · {names[ticker]}" if ticker in names else ticker,
        accept_new_options=not demo,
    )
    tickers = list(dict.fromkeys(ticker.strip().upper() for ticker in entries if ticker.strip()))
    with st.form(f"allocation_{demo}_{','.join(tickers)}"):
        capital = st.number_input("Initial capital (USD)", min_value=1.0,
                                  value=float(saved["capital"]) if saved else 10_000.0, step=100.0)
        period = "1y" if demo else st.selectbox("History window", ["6mo", "1y", "2y", "5y"],
                                                index=["6mo", "1y", "2y", "5y"].index(saved["period"]) if saved else 1)
        allocation = {}
        if tickers:
            equal = round(100 / len(tickers), 4)
            defaults = [equal] * (len(tickers) - 1) + [round(100 - equal * (len(tickers) - 1), 4)]
            if saved and set(saved["weights"].index) == set(tickers):
                defaults = [float(saved["weights"][ticker] * 100) for ticker in tickers]
            elif demo and set(tickers) == set(DEMO_WEIGHTS):
                defaults = [DEMO_WEIGHTS[ticker] * 100 for ticker in tickers]
            elif legacy_tickers and set(tickers) == set(legacy_tickers) and "Weight (%)" in legacy:
                previous = legacy.drop_duplicates("Ticker").set_index("Ticker")["Weight (%)"].reindex(tickers)
                if previous.between(0, 100).all():
                    defaults = previous.tolist()
            for ticker, default in zip(tickers, defaults):
                allocation[ticker] = st.number_input(
                    f"{ticker} weight (%)", 0.0, 100.0, default, step=1.0, format="%.4f", key=f"weight_{demo}_{ticker}"
                ) / 100
        submitted = st.form_submit_button("Save and analyse", type="primary")
    if submitted:
        try:
            with st.spinner("Preparing portfolio history…"):
                save_portfolio(allocation, capital, demo, period)
            st.rerun()
        except ValueError as error:
            st.error(str(error))
        except Exception:
            st.error("Market data could not be loaded. Check the tickers, try again, or use the synthetic demo.")

if portfolio is None:
    st.info("Select stocks and set their weights. The weights must total 100%.")
    st.page_link("pages/2_Stock_Picking.py", label="Open stock picking")
    st.stop()

describe_history(portfolio)
show_metrics(portfolio["metrics"])
describe_rate(portfolio)
st.caption(METRIC_METHOD)
st.subheader("Historical portfolio value")
st.metric("Last historical value", f'${portfolio["values"].iloc[-1]:,.2f}')
plot_performance(portfolio["values"])
st.caption(VALUE_METHOD)
st.subheader("Capital allocation")
holdings = portfolio["holdings"].rename(columns={"company": "Company", "sector": "Sector"})
holdings["Weight (%)"] = holdings["weight"] * 100
st.dataframe(holdings[["Company", "Sector", "Weight (%)"]].sort_values("Weight (%)", ascending=False),
             column_config={"Weight (%)": st.column_config.NumberColumn(format="%.2f")})
sectors = sector_weights(portfolio).mul(100).rename("Weight (%)").rename_axis("Sector").reset_index()
plot_pie(sectors[sectors["Weight (%)"] > 0], "Sector")
st.page_link("pages/4_Portfolio_Optimizer.py", label="Compare allocations")
