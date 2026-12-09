# Course connections

## Business value

Investors can see allocations, risk indicators and forecasts in separate tools, but still have to connect the figures to their own questions. Portfolio Copilot gives a user one place to compare their starting weights with two sample-based alternatives and understand the trade-offs. The assistant can explain why a larger capital weight increases concentration while portfolio volatility depends on the historical price paths of all holdings.

## AI Canvas

| Component | Application |
| --- | --- |
| Prediction | Prophet projects an adjusted stock price or the USD value of a specified allocation. Each result includes a date, horizon and model interval. |
| Judgment | The user supplies objectives and constraints, decides which risks matter, and interprets whether past volatility and model uncertainty fit the decision. |
| Action | The user inspects sector exposure, compares the current allocation with the simulated alternatives, and can revise the weights in the app. |
| Outcome | The user can explain what changed between allocations and why a historical result or forecast might be relevant to their decision. |
| Data and feedback | Inputs include adjusted closes, weights, optional company metadata, calendars and a reference rate. A user can correct tickers, weights or the history window and repeat the analysis. Feedback is available through the user's corrections during the session. |

## Evaluation and KPIs

| Proposed KPI | How to measure it |
| --- | --- |
| Analysis completion | Ask participants to build a portfolio, locate its largest sector, and identify the simulated allocation with the lowest historical volatility. Count completed tasks. |
| Interpretation accuracy | Score answers against a rubric covering weight concentration, annualized volatility, Sharpe and the meaning of the interval. |
| Answer grounding | Evaluate a fixed set of portfolio questions. Compare every quantitative claim with the relevant context field. Include missing-data questions and count unsupported claims. |
| Decision quality | Ask participants to explain one trade-off and identify that the comparison is in-sample. Score the explanations with a fixed rubric. |
| Time and availability | Time the same tasks with and without the assistant. Track successful, failed and unavailable model requests separately. |

These are proposed measures. The project has no controlled user-study results or measured performance gains.

## Human review

The user checks the source, date range and assumptions before interpreting a result. The demo uses fictional companies and synthetic stock prices. The app surfaces forecasts separately from the historical comparison. Google Gemini explains the Python-calculated figures supplied with the question and is instructed to acknowledge missing data. Users can inspect the same charts and tables to verify a response.
