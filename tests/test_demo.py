import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import httpx
import pandas as pd
from google import genai
from streamlit.testing.v1 import AppTest

from utils.copilot import MAX_CONTEXT_LENGTH, bounded_context
from utils.forecast_utils import future_sessions


def press(app, label):
    next(button for button in app.button if button.label == label).click()
    return app.run()


class CopilotFlowTest(unittest.TestCase):
    def assert_page_ok(self, app):
        self.assertFalse(app.exception, [error.message for error in app.exception])

    def test_example_portfolio_without_network(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "", "FRED_API_KEY": ""}), patch(
            "utils.market_data.yf.Ticker", side_effect=AssertionError("Demo must use local data")
        ) as yahoo:
            app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "Home.py"), default_timeout=45).run()
            self.assert_page_ok(app)
            press(app, "Load demo portfolio")
            self.assert_page_ok(app)
            self.assertIn("Build and analyse", [title.value for title in app.title])
            self.assertAlmostEqual(app.session_state["portfolio"]["values"].iloc[0], 10_000)

            app.switch_page("pages/4_Portfolio_Optimizer.py").run()
            self.assert_page_ok(app)
            self.assertTrue(any("10,000 long-only" in caption.value for caption in app.caption))

            app.switch_page("pages/5_Stock_Forecast.py").run()
            self.assert_page_ok(app)
            press(app, "Generate stock forecast")
            self.assert_page_ok(app)
            self.assertIn("Stock · DEMO-TECH", app.session_state["forecast_context"])

            app.switch_page("pages/6_Portfolio_Forecast.py").run()
            press(app, "Generate portfolio forecast")
            self.assert_page_ok(app)
            self.assertIn("Portfolio · Current allocation", app.session_state["forecast_context"])

            app.switch_page("pages/7_Ask_Copilot.py").run()
            self.assert_page_ok(app)
            self.assertTrue(app.chat_input[0].disabled)
            self.assertTrue(any("GEMINI_API_KEY" in info.value for info in app.info))

            requests = []
            status = 200

            def respond(request):
                requests.append(request)
                if status is None:
                    raise httpx.ReadTimeout("simulated timeout", request=request)
                if status == 429:
                    return httpx.Response(429, json={
                        "error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "message": "provider details"}
                    })
                return httpx.Response(200, json={
                    "candidates": [{"content": {"role": "model", "parts": [{"text": "Simulated answer."}]}}]
                })

            original_client = genai.Client

            def use_simulated_api(**kwargs):
                kwargs["http_options"].client_args = {"transport": httpx.MockTransport(respond)}
                return original_client(**kwargs)

            with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), patch(
                "utils.copilot.genai.Client", side_effect=use_simulated_api
            ):
                app.run()
                self.assertEqual(len(requests), 0)
                press(app, "How diversified is my portfolio?")
                self.assert_page_ok(app)
                self.assertEqual(len(requests), 1)
                sent = json.loads(requests[0].content)
                system = sent["systemInstruction"]["parts"][0]["text"]
                context = json.loads(system.split("Portfolio context:\n", 1)[1])
                self.assertEqual(context["concentration"]["invested_positions"], 4)
                self.assertIn("Portfolio \u00b7 Current allocation", context["prophet_forecasts"])
                self.assertEqual(sent["contents"][-1]["parts"][0]["text"], "How diversified is my portfolio?")
                self.assertEqual(sent["generationConfig"]["maxOutputTokens"], 650)
                self.assertNotIn("test-key", requests[0].content.decode())
                app.run()
                self.assertEqual(len(requests), 1)

                status = 429
                press(app, "What do volatility and the Sharpe ratio mean?")
                self.assert_page_ok(app)
                self.assertIn("429", app.error[0].value)
                self.assertNotIn("provider details", app.error[0].value)
                self.assertEqual(len(requests), 2)
                self.assertEqual(json.loads(requests[-1].content)["contents"][-2]["role"], "model")
                status = None
                press(app, "What do volatility and the Sharpe ratio mean?")
                self.assertIn("in time", app.error[0].value)
                self.assertEqual(len(requests), 3)
                self.assertEqual(len(app.session_state["copilot_messages"]), 2)

                status = 200
                second = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "Home.py"), default_timeout=45)
                second.secrets["GEMINI_API_KEY"] = "session-test-key"
                second.secrets["GEMINI_MODEL"] = "gemini-test-model"
                second.run()
                self.assertNotIn("portfolio", second.session_state)
                press(second, "Load demo portfolio")
                second.number_input[0].set_value(12_500)
                press(second, "Save and analyse")
                second.switch_page("pages/7_Ask_Copilot.py").run()
                self.assert_page_ok(second)
                self.assertEqual(second.session_state["copilot_messages"], [])
                press(second, "How diversified is my portfolio?")
                self.assert_page_ok(second)
                self.assertEqual(len(requests), 4)
                self.assertIn("gemini-test-model", requests[-1].url.path)
                self.assertEqual(requests[-1].headers["x-goog-api-key"], "session-test-key")
                second_request = json.loads(requests[-1].content)
                self.assertEqual(len(second_request["contents"]), 1)
                second_context = json.loads(
                    second_request["systemInstruction"]["parts"][0]["text"].split("Portfolio context:\n", 1)[1]
                )
                self.assertEqual(second_context["initial_capital"], 12_500)
                self.assertEqual(app.session_state["portfolio"]["capital"], 10_000)
            app.switch_page("pages/3_Portfolio_Visualizer.py").run()
            app.number_input(key="weight_True_DEMO-TECH").set_value(40)
            press(app, "Save and analyse")
            self.assertTrue(any("100%" in error.value for error in app.error))
            self.assertAlmostEqual(app.session_state["portfolio"]["weights"]["DEMO-TECH"], 0.45)
            app.number_input(key="weight_True_DEMO-CARE").set_value(30)
            press(app, "Save and analyse")
            self.assertAlmostEqual(app.session_state["portfolio"]["weights"]["DEMO-TECH"], 0.40)
            self.assert_page_ok(app)
            self.assertNotIn("forecast_context", app.session_state)
            self.assertNotIn("copilot_messages", app.session_state)
            yahoo.assert_not_called()

    def test_large_portfolio_context_is_bounded(self):
        holdings = [{"Ticker": f"STOCK{i}", "company": f"Company number {i}", "weight": 0.001} for i in range(1000)]
        changes = {holding["Ticker"]: i / 1000 for i, holding in enumerate(holdings)}
        context = {
            "holdings": holdings,
            "sector_weights": {"Sector": 1.0},
            "simulation": {"alternatives": {
                "Example": {"weights": changes, "weight_differences_percentage_points": changes}
            }},
            "prophet_forecasts": {},
            "historical_metrics": {"annualized_return": 0.06},
        }
        encoded = bounded_context(context)
        self.assertLessEqual(len(encoded), MAX_CONTEXT_LENGTH)
        data = json.loads(encoded)
        self.assertEqual(len(data["holdings"]), 12)
        self.assertEqual(data["historical_metrics"], context["historical_metrics"])
        self.assertIn("context_scope", data)

    def test_market_calendar_skips_nyse_holiday(self):
        self.assertEqual(
            future_sessions("2024-07-03", 2, ["NYSE"]).tolist(),
            [pd.Timestamp("2024-07-05"), pd.Timestamp("2024-07-08")],
        )
