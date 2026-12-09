import unittest

import numpy as np
import pandas as pd

from utils.optimizer_utils import align_prices, historical_metrics, portfolio_value, simulate_allocations, validated_weights


class PortfolioCalculationsTest(unittest.TestCase):
    def setUp(self):
        self.prices = pd.DataFrame(
            {"B": [100, 100, 80], "A": [10, 20, 20]}, index=pd.date_range("2024-01-02", periods=3)
        )
        self.weights = {"A": 0.75, "B": 0.25}

    def test_initial_capital_is_split_into_holdings(self):
        np.testing.assert_allclose(portfolio_value(self.prices, self.weights, 1_000), [1_000, 1_750, 1_700])

    def test_portfolio_value_is_independent_of_column_order(self):
        pd.testing.assert_series_equal(
            portfolio_value(self.prices, self.weights), portfolio_value(self.prices[["A", "B"]], self.weights)
        )
        with self.assertRaisesRegex(ValueError, "must match"):
            portfolio_value(self.prices, {"A": 1.0})

    def test_invalid_allocations_and_capital_are_rejected(self):
        for weights in ({}, {"A": -0.5, "B": 1.5}, {"A": 0.95}, {"A": np.nan}, {"A": np.inf}):
            with self.subTest(weights=weights), self.assertRaises(ValueError):
                validated_weights(weights)
        with self.assertRaisesRegex(ValueError, "only once"):
            validated_weights(pd.Series([0.5, 0.5], index=["A", "A"]))
        with self.assertRaisesRegex(ValueError, "positive"):
            portfolio_value(self.prices, self.weights, 0)

    def test_missing_prices_use_only_prior_observations(self):
        raw = pd.DataFrame({
            "B": [10.0, None, 12.0, None, 15.0, None],
            "A": [None, 20.0, 21.0, 22.0, 23.0, 24.0],
        }, index=pd.date_range("2024-01-02", periods=6))
        aligned, count = align_prices(raw, ["A", "B"])
        self.assertEqual(list(aligned.columns), ["A", "B"])
        self.assertEqual(aligned.index[0], raw.index[2])
        self.assertEqual(aligned.index[-1], raw.index[4])
        self.assertEqual(aligned["B"].tolist(), [12.0, 12.0, 15.0])
        self.assertEqual(count, 1)

    def test_long_gaps_and_unknown_tickers_are_rejected(self):
        raw = pd.DataFrame({"A": [1.0, None, None, None, None, 2.0], "B": [2.0] * 6})
        with self.assertRaisesRegex(ValueError, "unfilled gaps"):
            align_prices(raw, ["A", "B"])
        with self.assertRaisesRegex(ValueError, "MISSING"):
            align_prices(raw, ["MISSING"])

    def test_seed_and_metrics_are_consistent(self):
        metrics, selected = simulate_allocations(self.prices, 0.02, count=100)
        reordered, same = simulate_allocations(self.prices[["A", "B"]], 0.02, count=100)
        pd.testing.assert_frame_equal(metrics, reordered)
        for label in selected:
            pd.testing.assert_series_equal(selected[label], same[label])
        low_volatility = historical_metrics(portfolio_value(self.prices, selected["Lowest simulated volatility"]), 0.02)
        self.assertAlmostEqual(low_volatility["annualized_volatility"], metrics["annualized_volatility"].min())

    def test_constant_asset_has_no_sharpe(self):
        prices = self.prices[["A"]] * 0 + 1
        self.assertIsNone(historical_metrics(portfolio_value(prices, {"A": 1}), 0.02)["sharpe_ratio"])
        _, selected = simulate_allocations(prices, 0.02, count=10)
        self.assertNotIn("Highest simulated Sharpe", selected)
