# Five-minute demo script

Start Streamlit from the repository root. For live chat, configure the Gemini API key before recording. Verify the app can reach the service. The demo uses fictional companies and synthetic daily stock prices. Its charts and calculations run locally.

| Time | Show | Say |
| --- | --- | --- |
| 0:00–0:35 | Home, then **Load demo portfolio** | “I want to understand the concentration of my portfolio and see what changes if I reduce its historical volatility. This demo uses fictional companies and synthetic stock prices, so the historical figures are reproducible.” |
| 0:35–1:25 | In **Portfolio Visualizer**, open **Portfolio settings**. Change DEMO-TECH from 45% to 40% and DEMO-CARE from 25% to 30%, then save. | “I allocate the starting capital by percentage. The value chart follows those initial positions through time. I can check the annualized return, volatility, Sharpe and sector mix from the same history.” |
| 1:25–2:30 | Open **Portfolio Optimizer**. Point to the lowest-volatility simulated allocation, its weight changes and its historical line. | “Python samples 10,000 long-only allocations. I can see which holdings gain or lose weight in the lowest-volatility sample. The app picked and evaluated the alternatives using the same period, so this is an in-sample comparison.” |
| 2:30–3:25 | Open **Portfolio Forecast**. Keep the current allocation and generate a forecast for 20 market sessions. | “Prophet extrapolates patterns from the historical value series. The chart shows a projected endpoint and a model interval. The date comes from the exchange calendar, and the interval reflects the assumptions of the model.” |
| 3:25–4:35 | Open **Ask Copilot**. Click the minimum-volatility comparison question. Check one claim against the weights or metrics table. Ask about the forecast interval if time allows. | “The assistant receives the calculated figures and explains them. I can verify the figures in the comparison. If a number is missing, I want the assistant to say so.” |
| 4:35–5:00 | Return to the allocation table. | “The comparison helps me frame a decision. My investment goals and judgment determine whether the trade-off fits my needs.” |

If chat is unavailable during recording, show the setup message and the clickable examples. Use the displayed tables to walk through one answer aloud and identify it as your interpretation. No recorded model responses are packaged.
