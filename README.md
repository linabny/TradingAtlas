# TradingAtlas

Arnaud Aubry · Yanis Asma · Lina Benyamina · Jean Mizrahi

TradingAtlas is an ESSEC Advanced AI Algorithms project built on an existing Streamlit portfolio application. It helps users see where their capital is concentrated, compare alternative allocations on a common history, and ask Google Gemini to explain the figures calculated by the app.

The original application already provided stock screening, a watchlist, portfolio charts, random allocation simulations, and Prophet forecasts. This project adds a shared portfolio and data workflow, consistent buy-and-hold calculations, reproducible allocation comparisons, exchange-session forecasts, a synthetic demo, and a Gemini assistant that receives the calculated context.

## Live demo

[Launch TradingAtlas](https://linabny-tradingatlas-home-cjua6b.streamlit.app/)

Click **Load demo portfolio** to explore the application with synthetic data.

## Install and run

Use Python 3.12. Run these commands from the repository root in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run Home.py
```

Open the local address displayed by Streamlit. On macOS or Linux, use `.venv/bin/python` in place of `.\.venv\Scripts\python.exe`.

Run the automated checks with the same environment.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Enable Gemini locally

1. Open [Google AI Studio API keys](https://aistudio.google.com/apikey). Sign in, choose or create a project with free-tier API access, and create an API key. Use a project with billing disabled if you want to avoid API charges. [Google API key guide](https://aistudio.google.com/docs/api-key)
2. From the repository root, copy the example only if `.env` does not already exist.

   ```powershell
   if (!(Test-Path .env)) { Copy-Item .env.example .env }
   ```

3. Open `.env` and set `GEMINI_API_KEY` to your own key. Leave `GEMINI_MODEL=gemini-3.1-flash-lite` or change it to a model available on your project's tier. Google lists free-tier text input and output for the default model. Other models can require billing, and free quotas vary by project and can change. [Gemini pricing](https://aistudio.google.com/docs/pricing#gemini-3.1-flash-lite) ? [Rate limits](https://aistudio.google.com/docs/rate-limits)
4. Start or restart Streamlit with the command above. Load the demo portfolio and open **Ask Copilot**.

FRED remains optional. Set `FRED_API_KEY` locally or in app secrets to use the U.S. Treasury 10-year constant-maturity observation dated on or before the portfolio's first valuation date. The app displays the source, reference date, observation date when available, and 2% fallback when an observation is unavailable. The demo always uses the fixed 2% assumption. [FRED DGS10](https://fred.stlouisfed.org/series/DGS10)

## Deploy on Streamlit Community Cloud

1. Review the working tree and the Git history before publishing. The earlier repository history contains a former hardcoded FRED fallback. Publish from history that excludes any committed secrets. Review staged paths with `git diff --cached --name-only`. Keep your real `.env` and `.streamlit/secrets.toml` private.
2. After pushing a secret-free version, open [Streamlit Community Cloud](https://share.streamlit.io/), select **Create app**, and choose the GitHub repository and branch. Use `Home.py` as the entry point. Set Python 3.12 in **Advanced settings**. [Deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
3. In **Advanced settings > Secrets**, copy the structure of [the secrets example](.streamlit/secrets.toml.example) and fill in the values in that dashboard. `GEMINI_API_KEY` enables chat. `GEMINI_MODEL` and `FRED_API_KEY` are optional. Save and deploy. You can update these values later from the app's **Settings > Secrets**. [Secrets management](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)
4. Load the synthetic portfolio in the deployed app and verify that **Ask Copilot** answers a question.

Visitors to the public deployment use the owner's Gemini project quota. Anyone running the repository locally needs their own key. Gemini calls are made only when a visitor submits a question or clicks an example, with no automatic retries or paid model fallback. A missing key or exhausted quota leaves the financial tools available.

Each Streamlit session has its own portfolio, forecasts, and conversation. On submission, the app sends calculated portfolio context and recent messages to Google. Large portfolios send a summary with unchanged aggregate metrics. Keep personal or confidential data out of the public app. Google's treatment of free-tier inputs and outputs depends on its terms. [Gemini API terms](https://aistudio.google.com/docs/terms)

## User guide

1. **Stock Picking**. Filter the existing catalogue by index and add companies to the watchlist. Open a market profile on demand to see prices and available ratios.
2. **Portfolio Visualizer**. Select tickers from the catalogue or type a Yahoo Finance symbol. Set the capital, history window and weights. Save the portfolio to see annualized return, volatility, Sharpe, historical USD value and sector allocation.
3. **Portfolio Optimizer**. Compare the current holdings with the lowest-volatility and highest-Sharpe allocations among 10,000 long-only samples. Review the percentage-point changes and historical value paths over the selection period.
4. **Stock Forecast and Portfolio Forecast**. Select an asset or allocation and generate a forecast over market sessions. The page shows the projected endpoint, change from the last observation and 80% model interval. Export the forecast as CSV if needed.
5. **Ask Copilot**. Choose an example or type a question. Ask about sector concentration, Sharpe, an alternative allocation, or a forecast you generated. Saving a new portfolio refreshes the context and clears the previous conversation and forecasts. The portfolio persists as you navigate in the same Streamlit session.

## Reproduce the demo offline

Click **Load demo portfolio** on the home page. The portfolio starts with USD 10,000 split across four fictional companies at 45%, 25%, 20% and 10%. Their tickers and daily stock prices are synthetic. The checked-in `Data/demo_prices.csv` covers 252 NYSE sessions from 2 January through 31 December 2024. It was generated with seed 42 using a shared random component and individual random components. It contains no vendor prices or actual company performance.

The demo reads the CSV locally. Analysis, comparisons and both forecast pages run offline on the synthetic data. Chat requires a Gemini API key and internet access. Example questions and calculated results remain available to present without the service.

## Market data and assumptions

- Live historical adjusted closes, quote currencies and available company metadata come from Yahoo Finance through yfinance. Live requests run on demand when saving market settings, loading a market profile or generating a live stock forecast. Availability and ticker coverage depend on the provider. Keep downloaded market data local and consult the applicable terms for other uses. [yfinance data notice](https://github.com/ranaroussi/yfinance/blob/main/doc/source/index.rst) ? [Yahoo Terms of Service](https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html)
- For a separate local data export, run `.\.venv\Scripts\python.exe -m Data.download_prices AAPL MSFT --period 1y`. This writes adjusted USD prices to the ignored `Data/local/` folder. Running Streamlit does not invoke this script. The application uses the packaged synthetic CSV for its offline mode.
- Weights are percentages of initial capital, sum to 100%, and can include zero-weight comparison candidates. The buy-and-hold value is initial capital times the weighted sum of adjusted close ratios relative to the first shared date. The model uses fractional positions, no scheduled rebalancing, and USD valuation. Foreign closes use same-day or earlier FX observations, with a five-calendar-day age limit. Fees, taxes, and slippage are omitted.
- Valuation starts at the first date when every selected stock has a usable close and ends within their overlapping coverage. With known exchange calendars, the app uses their union during the history. Up to three missing rows carry forward the prior close. Longer gaps stop the calculation. With an unavailable calendar, the history uses the union of observed dates. Sector coverage can include an Unknown category.
- Historical annualized return is the arithmetic mean of daily returns multiplied by 252. Annualized volatility is the sample standard deviation multiplied by the square root of 252. Sharpe divides annualized return above the stated reference rate by annualized volatility. Near-zero volatility leaves Sharpe undefined. The fixed reference rate is an approximation, as is 252 when exchanges have different calendars. The historical metrics and alternative allocations use the same buy-and-hold valuation convention.
- NumPy samples 10,000 Dirichlet allocations with seed 42 over the selected tickers. The best reported allocations are the best among that sample. Selection and evaluation use the same history, so the comparison is in-sample and gives no evidence of out-of-sample performance. Concentration uses initial ticker and sector weights. It is distinct from contribution to portfolio risk.
- Prophet extrapolates an additive trend and supported weekly or yearly seasonality from the observed series. Future dates start after the last historical observation. A stock uses its exchange calendar, and a portfolio uses sessions common to the calendars of its invested holdings. Unknown exchange calendars block forecasts. Stock forecasts use adjusted quote-currency prices, and portfolio forecasts use USD values. Intervals are model estimates, can vary between fits, and have no guaranteed coverage. The model cannot anticipate market shocks and can extrapolate implausible values. [Prophet documentation](https://meta.github.io/prophet/docs/quick_start.html) · [Market calendars](https://pandas-market-calendars.readthedocs.io/)
- Streamlit provides the interface, pandas and NumPy perform calculations, Plotly renders charts, Prophet fits forecasts, and the official `google-genai` SDK handles question and answer requests. The assistant explains the supplied context. Users should verify its interpretation against the displayed results.

## ESSEC submission

- [AI usage log and original prompt](docs/ai_usage.md)
- [Course connections and AI Canvas](docs/course_connections.md)
