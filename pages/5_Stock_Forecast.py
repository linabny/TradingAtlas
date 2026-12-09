import streamlit as st

from utils.forecast_utils import ASSUMPTIONS, display_forecast, forecast_summary, run_forecast
from utils.market_data import DEMO_ASSETS, DEMO_SOURCE, LIVE_SOURCE, catalog, demo_prices, stock_history
from utils.portfolio_state import active_portfolio
from utils.styles_utils import apply_styles

st.set_page_config(page_title="Stock Forecast", layout="wide")
apply_styles()
st.title("Stock forecast")
portfolio = active_portfolio()
demo = st.radio("Data source", ["Market data", "Synthetic demo"],
                index=int(bool(portfolio and portfolio["demo"])), horizontal=True) == "Synthetic demo"
if demo:
    options = list(DEMO_ASSETS)
else:
    saved_tickers = list(portfolio["weights"].index) if portfolio and not portfolio["demo"] else []
    options = list(dict.fromkeys([*saved_tickers, *st.session_state.get("watchlist", []), *catalog()["Ticker"]]))
ticker = st.selectbox("Ticker", options, accept_new_options=not demo).strip().upper()
horizon = st.slider("Horizon (market sessions)", 1, 252, 20)
if st.button("Generate stock forecast", type="primary"):
    try:
        with st.spinner("Fitting Prophet…"):
            if demo:
                history, calendars, source, unit = demo_prices()[ticker], ("NYSE",), DEMO_SOURCE, "USD"
            else:
                data, meta, _ = stock_history(ticker, "2y")
                history = data["Close"].dropna()
                calendars, source = (meta["calendar"],), LIVE_SOURCE
                unit = meta["currency"] or "quote units"
            forecast = run_forecast(history, horizon, calendars)
            summary = forecast_summary(history, forecast, calendars, source, unit)
        st.session_state.stock_forecast = (ticker, demo, horizon, history, forecast, summary)
        if portfolio and portfolio["demo"] == demo and ticker in portfolio["weights"]:
            st.session_state.setdefault("forecast_context", {})[f"Stock · {ticker}"] = summary
    except ValueError as error:
        st.error(str(error))
    except Exception:
        st.error("Could not load stock history or fit Prophet for this ticker.")

saved = st.session_state.get("stock_forecast")
if saved and saved[:3] == (ticker, demo, horizon):
    display_forecast(*saved[3:], label="Adjusted price")
else:
    st.caption(ASSUMPTIONS)
