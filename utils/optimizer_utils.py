import numpy as np
import pandas as pd

SESSIONS_PER_YEAR = 252
SIMULATION_SEED = 42
SIMULATIONS = 10_000
VALUE_METHOD = (
    "Buy and hold from the first shared date. Weights are shares of initial capital. "
    "Adjusted closing prices are divided by their first values to track each holding."
)
METRIC_METHOD = (
    "Annualized return and volatility use the mean and sample standard deviation of daily "
    "portfolio returns, scaled by 252 and its square root, respectively. Sharpe is annualized "
    "return above the reference rate divided by annualized volatility."
)


def validated_weights(allocation):
    weights = pd.Series(allocation, dtype=float)
    if weights.empty or not weights.index.is_unique:
        raise ValueError("Select at least one holding and use each ticker only once.")
    if not np.isfinite(weights).all() or (weights < 0).any():
        raise ValueError("Use finite, non-negative weights.")
    if not np.isclose(weights.sum(), 1, atol=1e-8, rtol=0):
        raise ValueError("Weights must add up to 100%.")
    return weights / weights.sum()


def align_prices(raw, tickers):
    if not raw.columns.is_unique or not raw.index.is_unique:
        raise ValueError("Price dates and ticker columns must be unique.")
    prices = raw.reindex(columns=list(tickers)).sort_index()
    prices = prices.where(np.isfinite(prices) & prices.gt(0))
    missing = prices.columns[prices.isna().all()].tolist()
    if missing:
        raise ValueError(f"No usable prices for {', '.join(missing)}.")
    start = max(prices[ticker].first_valid_index() for ticker in prices.columns)
    end = min(prices[ticker].last_valid_index() for ticker in prices.columns)
    overlap = prices.loc[(prices.index >= start) & (prices.index <= end)]
    shared_dates = overlap.dropna().index
    if shared_dates.empty:
        raise ValueError("No start date has an observed close for every holding.")
    overlap = overlap.loc[shared_dates[0]:]
    filled = overlap.ffill(limit=3)
    if len(filled) < 3 or filled.isna().any().any():
        raise ValueError("Use an overlapping history with at least three dates and no unfilled gaps.")
    return filled, int(overlap.isna().sum().sum())


def portfolio_value(prices, allocation, capital=10_000):
    weights = validated_weights(allocation)
    if set(prices.columns) != set(weights.index) or not prices.columns.is_unique:
        raise ValueError("Price columns and allocation tickers must match.")
    if not np.isfinite(capital) or capital <= 0:
        raise ValueError("Initial capital must be positive and finite.")
    if prices.empty or not (np.isfinite(prices) & prices.gt(0)).all().all():
        raise ValueError("Use aligned, positive and finite prices.")
    return (prices.div(prices.iloc[0]) @ weights.reindex(prices.columns) * capital).rename("Value")


def _path_metrics(values, risk_free_rate):
    changes = values[1:] / values[:-1] - 1
    annual_return = changes.mean(axis=0) * SESSIONS_PER_YEAR
    volatility = changes.std(axis=0, ddof=1) * np.sqrt(SESSIONS_PER_YEAR)
    sharpe = np.full_like(volatility, np.nan)
    np.divide(annual_return - risk_free_rate, volatility, out=sharpe, where=volatility > 1e-12)
    return annual_return, volatility, sharpe


def historical_metrics(value, risk_free_rate):
    annual_return, volatility, sharpe = _path_metrics(value.to_numpy(), risk_free_rate)
    return {
        "annualized_return": float(annual_return),
        "annualized_volatility": float(volatility),
        "sharpe_ratio": float(sharpe) if np.isfinite(sharpe) else None,
    }


def simulate_allocations(prices, risk_free_rate, count=SIMULATIONS, seed=SIMULATION_SEED):
    tickers = prices.columns.sort_values()
    rng = np.random.default_rng(seed)
    weights = rng.dirichlet(np.ones(len(tickers)), size=count)
    normalized = (prices[tickers] / prices[tickers].iloc[0]).to_numpy()
    batches = [
        np.column_stack(_path_metrics(normalized @ batch.T, risk_free_rate))
        for batch in np.array_split(weights, (count + 511) // 512)
    ]
    metrics = pd.DataFrame(
        np.concatenate(batches), columns=["annualized_return", "annualized_volatility", "sharpe_ratio"]
    )
    weight_table = pd.DataFrame(weights, columns=tickers)
    selected = {"Lowest simulated volatility": weight_table.loc[metrics["annualized_volatility"].idxmin()]}
    sharpe = metrics["sharpe_ratio"].dropna()
    if not sharpe.empty:
        selected["Highest simulated Sharpe"] = weight_table.loc[sharpe.idxmax()]
    return metrics, selected
