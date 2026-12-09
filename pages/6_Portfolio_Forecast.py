import streamlit as st

from utils.forecast_utils import ASSUMPTIONS, display_forecast, forecast_summary, run_forecast
from utils.portfolio_state import describe_history, portfolio_comparison, require_portfolio
from utils.styles_utils import apply_styles

st.set_page_config(page_title="Portfolio Forecast", layout="wide")
apply_styles()
st.title("Portfolio forecast")
portfolio = require_portfolio()
describe_history(portfolio)
_, allocations, values, _ = portfolio_comparison(portfolio)
name = st.selectbox("Allocation", values.columns)
horizon = st.slider("Horizon (market sessions)", 1, 252, 20)
if st.button("Generate portfolio forecast", type="primary"):
    invested = allocations[name][allocations[name] > 0].index
    calendars = tuple(portfolio["holdings"].loc[invested, "calendar"])
    try:
        with st.spinner("Fitting Prophet…"):
            history = values[name]
            forecast = run_forecast(history, horizon, calendars)
            summary = forecast_summary(history, forecast, calendars, portfolio["source"], "USD")
        st.session_state.portfolio_forecast = (name, horizon, history, forecast, summary)
        st.session_state.setdefault("forecast_context", {})[f"Portfolio · {name}"] = summary
    except ValueError as error:
        st.error(str(error))
    except Exception:
        st.error("Prophet could not fit this portfolio history.")

saved = st.session_state.get("portfolio_forecast")
if saved and saved[:2] == (name, horizon):
    display_forecast(*saved[2:], label="Portfolio value")
else:
    st.caption(ASSUMPTIONS)
st.page_link("pages/7_Ask_Copilot.py", label="Ask about your forecasts")
