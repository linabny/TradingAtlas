import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.optimizer_utils import METRIC_METHOD, SIMULATION_SEED
from utils.portfolio_state import describe_history, describe_rate, portfolio_comparison, require_portfolio
from utils.styles_utils import apply_styles

st.set_page_config(page_title="Compare Allocations", layout="wide")
apply_styles()
st.title("Compare allocations")
portfolio = require_portfolio()
describe_history(portfolio)
describe_rate(portfolio)
cloud, allocations, values, metrics = portfolio_comparison(portfolio)
st.caption(f"{len(cloud):,} long-only allocations sampled with seed {SIMULATION_SEED}. "
           "The comparison uses the same historical period to select and evaluate the alternatives.")
if "Highest simulated Sharpe" not in allocations:
    st.info("Sharpe is unavailable for portfolios with zero volatility.")

summary = pd.DataFrame(metrics).T.rename(columns={
    "annualized_return": "Annualized return (%)",
    "annualized_volatility": "Annualized volatility (%)",
    "sharpe_ratio": "Sharpe ratio",
})
summary.iloc[:, :2] *= 100
st.dataframe(summary.round(2))
st.caption(METRIC_METHOD)

scored = cloud.dropna(subset=["sharpe_ratio"])
unscored = cloud[cloud["sharpe_ratio"].isna()]
figure = go.Figure()
if not unscored.empty:
    figure.add_scattergl(
        x=unscored["annualized_volatility"] * 100, y=unscored["annualized_return"] * 100,
        name="Sharpe unavailable", mode="markers", marker={"size": 5, "color": "#64748b", "opacity": 0.45},
        hovertemplate="Volatility %{x:.2f}%<br>Return %{y:.2f}%<extra>Sharpe unavailable</extra>",
    )
if not scored.empty:
    figure.add_scattergl(
        x=scored["annualized_volatility"] * 100, y=scored["annualized_return"] * 100,
        name="Simulated allocations", mode="markers", customdata=scored["sharpe_ratio"],
        marker={
            "size": 5, "opacity": 0.6, "color": scored["sharpe_ratio"],
            "colorscale": "Viridis", "showscale": True, "colorbar": {"title": "Sharpe ratio"},
        },
        hovertemplate="Volatility %{x:.2f}%<br>Return %{y:.2f}%<br>Sharpe %{customdata:.2f}<extra></extra>",
    )

styles = (
    ("#263965", "circle"), ("#ac2b82", "diamond"), ("#d15222", "star"),
)
for (name, row), (color, symbol) in zip(summary.iterrows(), styles):
    figure.add_scatter(
        x=[row["Annualized volatility (%)"]], y=[row["Annualized return (%)"]],
        name=name, mode="markers",
        marker={"size": 14, "color": color, "symbol": symbol, "line": {"width": 1.5, "color": "white"}},
        hovertemplate="Volatility %{x:.2f}%<br>Return %{y:.2f}%",
    )
figure.update_layout(
    title="Simulated allocation comparison",
    xaxis_title="Annualized volatility (%)", yaxis_title="Annualized return (%)",
    legend={"orientation": "h", "y": -0.22, "yanchor": "top"},
)
st.plotly_chart(
    figure, alt="Annualized return versus volatility for simulated allocations, colored by Sharpe where available.",
)

st.subheader("Allocation weights (%)")
weight_table = pd.DataFrame(allocations) * 100
st.dataframe(weight_table.round(2))
st.subheader("Change from current allocation (percentage points)")
st.dataframe(weight_table.drop(columns="Current allocation").sub(weight_table["Current allocation"], axis=0).round(2))

st.subheader("Historical valuation on the selection period")
figure = px.line(values, labels={"index": "Date", "value": "Portfolio value (USD)", "variable": "Allocation"})
st.plotly_chart(figure)
st.page_link("pages/7_Ask_Copilot.py", label="Ask the assistant")
