import streamlit as st

from utils.portfolio_state import active_portfolio, load_demo
from utils.styles_utils import apply_styles

st.set_page_config(page_title="TradingAtlas", page_icon="💹", layout="wide")
apply_styles()
st.title("TradingAtlas")
st.markdown("Build a stock portfolio, compare allocations on a shared history, and ask Gemini to explain the results.")
st.caption("ESSEC · Advanced AI Algorithms · Arnaud Aubry · Yanis Asma · Lina Benyamina · Jean Mizrahi")

if st.button("Load demo portfolio", type="primary"):
    load_demo()
    st.switch_page("pages/3_Portfolio_Visualizer.py")

portfolio = active_portfolio()
if portfolio:
    st.caption(f'{len(portfolio["weights"])} selected stocks · {portfolio["source"]}')

cards = (
    ("stocks", "pages/2_Stock_Picking.py", "Select stocks", "\U0001f4c8", "Browse indices and build a watchlist."),
    ("portfolio", "pages/3_Portfolio_Visualizer.py", "Build and analyse", "\U0001f4ca",
     "Set your weights and review the portfolio's history."),
    ("compare", "pages/4_Portfolio_Optimizer.py", "Compare allocations", "\u2699\ufe0f",
     "Compare your allocation with simulated alternatives."),
    ("stock_forecast", "pages/5_Stock_Forecast.py", "Stock forecast", "\U0001f4b0",
     "Explore a Prophet price forecast and its model interval."),
    ("portfolio_forecast", "pages/6_Portfolio_Forecast.py", "Portfolio forecast", "\U0001f4bc",
     "Explore the projected value of your allocation."),
    ("copilot", "pages/7_Ask_Copilot.py", "Ask Copilot", "\u2728",
     "Ask Gemini to explain the portfolio's figures."),
)

for row_start in (0, 3):
    for column, (key, page, label, icon, description) in zip(st.columns(3), cards[row_start:row_start + 3]):
        with column, st.container(border=True, key=f"home_card_{key}"):
            st.page_link(page, label=label, icon=icon, width="stretch")
            st.caption(description)
