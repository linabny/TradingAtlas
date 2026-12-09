import pandas as pd
import streamlit as st

from utils.forecast_utils import ASSUMPTIONS
from utils.market_data import (
    DATA_METHOD, DEMO_ASSETS, DEMO_SOURCE, DEMO_WEIGHTS, LIVE_SOURCE,
    demo_prices, market_prices, reference_rate,
)
from utils.optimizer_utils import (
    METRIC_METHOD, VALUE_METHOD, align_prices, historical_metrics, portfolio_value,
    simulate_allocations, validated_weights,
)


def save_portfolio(allocation, capital, demo, period="1y"):
    weights = validated_weights(allocation)
    if demo:
        raw = demo_prices()
        assets = {ticker: {**DEMO_ASSETS[ticker], "calendar": "NYSE", "currency": "USD"} for ticker in weights.index}
    else:
        raw, assets = market_prices(weights.index.tolist(), period)
    prices, filled = align_prices(raw, weights.index)
    values = portfolio_value(prices, weights, capital)
    start, end = [date.date().isoformat() for date in (prices.index[0], prices.index[-1])]
    rate = reference_rate(start, demo)
    holdings = pd.DataFrame.from_dict(assets, orient="index").rename_axis("Ticker")
    holdings["weight"] = weights
    st.session_state.portfolio = {
        "demo": demo, "prices": prices, "weights": weights, "holdings": holdings,
        "capital": capital, "values": values, "start": start, "end": end, "filled": filled,
        "source": DEMO_SOURCE if demo else LIVE_SOURCE, "period": period, "rate": rate,
        "metrics": historical_metrics(values, rate["annual_rate"]),
    }
    for key in ("forecast_context", "portfolio_forecast", "stock_forecast", "copilot_messages"):
        st.session_state.pop(key, None)


def load_demo():
    save_portfolio(DEMO_WEIGHTS, 10_000, demo=True)


def active_portfolio():
    portfolio = st.session_state.get("portfolio")
    return portfolio if isinstance(portfolio, dict) else None


def require_portfolio():
    portfolio = active_portfolio()
    if portfolio is None:
        st.info("Build a portfolio or load the example to get started.")
        st.page_link("pages/3_Portfolio_Visualizer.py", label="Build a portfolio")
        st.stop()
    return portfolio


def describe_history(portfolio):
    st.caption(f'{portfolio["source"]} · {portfolio["start"]} to {portfolio["end"]} · USD')
    if portfolio["filled"]:
        st.info(f'{portfolio["filled"]} missing price cells were carried forward. {DATA_METHOD}')


def describe_rate(portfolio):
    rate = portfolio["rate"]
    observation = (
        f' · observed {rate["observation_date"]}' if rate["observation_date"] else " · no market observation"
    )
    st.caption(
        f'Risk-free rate {rate["annual_rate"]:.2%} · {rate["source"]}{observation}'
        f' · reference date {rate["reference_date"]}'
    )


def show_metrics(metrics):
    sharpe = metrics["sharpe_ratio"]
    columns = st.columns(3)
    columns[0].metric("Annualized return", f'{metrics["annualized_return"]:.2%}',
                      help="Average daily return scaled to 252 sessions.")
    columns[1].metric("Annualized volatility", f'{metrics["annualized_volatility"]:.2%}',
                      help="Daily return variability scaled to one year.")
    columns[2].metric("Sharpe ratio", f"{sharpe:.2f}" if sharpe is not None else "Unavailable",
                      help="Annualized excess return per unit of volatility.")


def compare_allocations(prices, weights, capital, annual_rate):
    cloud, selected = simulate_allocations(prices, annual_rate)
    weights_by_name = {"Current allocation": weights, **selected}
    values = pd.DataFrame({
        name: portfolio_value(prices, allocation, capital) for name, allocation in weights_by_name.items()
    })
    metrics = {name: historical_metrics(values[name], annual_rate) for name in values}
    return cloud, weights_by_name, values, metrics


def portfolio_comparison(portfolio):
    if "comparison" not in portfolio:
        portfolio["comparison"] = compare_allocations(
            portfolio["prices"], portfolio["weights"], portfolio["capital"], portfolio["rate"]["annual_rate"]
        )
    return portfolio["comparison"]


def sector_weights(portfolio):
    return portfolio["holdings"].groupby("sector")["weight"].sum().sort_values(ascending=False)


def metric_difference(current, comparison):
    return {
        key: comparison[key] - value if comparison[key] is not None and value is not None else None
        for key, value in current.items()
    }


def copilot_context(portfolio):
    cloud, allocations, values, metrics = portfolio_comparison(portfolio)
    weights = portfolio["weights"]
    holdings = portfolio["holdings"].sort_values("weight", ascending=False)
    invested = weights[weights > 0]
    return {
        "data": {
            "source": portfolio["source"], "synthetic": portfolio["demo"],
            "start": portfolio["start"], "end": portfolio["end"], "currency": "USD",
            "forward_filled_cells": portfolio["filled"], "missing_data_method": DATA_METHOD,
        },
        "initial_capital": portfolio["capital"],
        "historical_end_value": float(portfolio["values"].iloc[-1]),
        "holdings": holdings.reset_index()[["Ticker", "company", "sector", "weight"]].to_dict("records"),
        "sector_weights": sector_weights(portfolio).to_dict(),
        "concentration": {
            "invested_positions": len(invested),
            "largest_weight": float(invested.max()),
            "top_three_weight": float(invested.nlargest(3).sum()),
            "effective_holdings_by_weight": float(1 / invested.pow(2).sum()),
            "scope": "Capital concentration only. Asset contributions to risk are unavailable.",
        },
        "historical_metrics": portfolio["metrics"],
        "value_method": VALUE_METHOD,
        "metrics_method": METRIC_METHOD,
        "risk_free_rate": portfolio["rate"],
        "simulation": {
            "count": len(cloud),
            "scope": "Best among seeded long-only samples. Allocations are selected and evaluated on the same history.",
            "alternatives": {
                name: {
                    "weights": allocation.to_dict(),
                    "weight_differences_percentage_points": ((allocation - weights) * 100).to_dict(),
                    "historical_metrics": metrics[name],
                    "metric_differences": metric_difference(metrics["Current allocation"], metrics[name]),
                    "historical_end_value": float(values[name].iloc[-1]),
                }
                for name, allocation in allocations.items() if name != "Current allocation"
            },
        },
        "prophet_model_assumptions": ASSUMPTIONS,
        "prophet_forecasts": st.session_state.get("forecast_context", {}),
    }
