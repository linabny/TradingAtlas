import pandas as pd
import pandas_market_calendars as mcal
import plotly.graph_objects as go
import streamlit as st
from prophet import Prophet

INTERVAL = 0.80
ASSUMPTIONS = (
    "Prophet fits an additive trend and weekly and yearly seasonality when supported by the history. "
    "It extrapolates those patterns from adjusted prices or portfolio values without news or external predictors. "
    "The 80% model interval illustrates model uncertainty and does not guarantee coverage."
)


def future_sessions(last_date, horizon, calendars):
    if not calendars or None in calendars:
        raise ValueError("A trading calendar is unavailable for at least one holding.")
    start = pd.Timestamp(last_date).normalize() + pd.Timedelta(days=1)
    end = start + pd.Timedelta(days=horizon * 4 + 30)
    common = None
    for name in sorted(set(calendars)):
        sessions = mcal.get_calendar(name).schedule(start_date=start, end_date=end).index
        common = sessions if common is None else common.intersection(sessions)
    if len(common) < horizon:
        raise ValueError("The calendars have too few shared sessions for this horizon.")
    return common[:horizon]


def run_forecast(history, horizon, calendars):
    if len(history) < 30:
        raise ValueError("Prophet needs at least 30 observed values for this application.")
    dates = future_sessions(history.index[-1], horizon, calendars)
    training = pd.DataFrame({"ds": history.index, "y": history.to_numpy()})
    model = Prophet(daily_seasonality=False, interval_width=INTERVAL)
    model.fit(training)
    return model.predict(pd.DataFrame({"ds": dates}))[["ds", "yhat", "yhat_lower", "yhat_upper"]]


def forecast_summary(history, forecast, calendars, source, unit):
    point = forecast.iloc[-1]
    return {
        "source": source, "unit": unit, "history_start": history.index[0].date().isoformat(),
        "history_end": history.index[-1].date().isoformat(), "last_observation": float(history.iloc[-1]),
        "forecast_end": point["ds"].date().isoformat(), "horizon_sessions": len(forecast),
        "exchange_calendars": sorted(set(calendars)), "point_forecast": float(point["yhat"]),
        "change_from_last_observation": float(point["yhat"] / history.iloc[-1] - 1),
        "lower_model_bound": float(point["yhat_lower"]), "upper_model_bound": float(point["yhat_upper"]),
        "interval_width": INTERVAL, "assumptions": ASSUMPTIONS,
    }


def display_forecast(history, forecast, summary, label):
    units = summary["unit"]
    st.caption(
        f'{summary["source"]} · history {summary["history_start"]} to {summary["history_end"]} · '
        f'{summary["horizon_sessions"]} market sessions through {summary["forecast_end"]} · '
        f'Shared calendar dates from {", ".join(summary["exchange_calendars"])}'
    )
    columns = st.columns(3)
    columns[0].metric(f"Forecast {label.lower()}", f'{summary["point_forecast"]:,.2f} {units}')
    columns[1].metric("Forecast change from last observation", f'{summary["change_from_last_observation"]:+.2%}')
    with columns[2]:
        st.caption("80% model interval")
        st.markdown(
            f'**Lower:** {summary["lower_model_bound"]:,.2f} {units}  \n'
            f'**Upper:** {summary["upper_model_bound"]:,.2f} {units}'
        )

    change = summary["change_from_last_observation"] * 100
    limit = max(10, abs(change) * 1.2)
    bands = (
        (-limit, -6, "Strong Sell", "darkred"),
        (-6, -2, "Sell", "red"),
        (-2, 2, "Hold", "orange"),
        (2, 6, "Buy", "green"),
        (6, limit, "Strong Buy", "darkgreen"),
    )
    signal = next(name for _, upper, name, _ in bands if change < upper)
    st.subheader(f"Forecast signal: {signal}")
    gauge = go.Figure(go.Indicator(
        mode="gauge+number",
        value=change,
        number={"suffix": "%", "valueformat": "+.2f", "font": {"size": 34}},
        title={"text": "Projected change"},
        gauge={
            "axis": {"range": [-limit, limit], "tickvals": [-6, -2, 0, 2, 6], "ticksuffix": "%"},
            "bar": {"thickness": 0},
            "steps": [{"range": [lower, upper], "color": color} for lower, upper, _, color in bands],
            "threshold": {"line": {"color": "#172033", "width": 6}, "thickness": 0.87, "value": change},
        },
    ))
    gauge.update_layout(height=280, margin={"l": 34, "r": 34, "t": 55, "b": 25})
    st.plotly_chart(
        gauge, config={"displayModeBar": False},
        alt=f"{signal} signal. Prophet projects a {change:+.2f} percent change from the last observed value.",
    )
    st.caption("The signal label uses only the projected change from the last observed value.")

    figure = go.Figure()
    figure.add_scatter(x=history.index, y=history, name="Historical", line={"color": "#334155"})
    figure.add_scatter(x=forecast["ds"], y=forecast["yhat_upper"], line={"width": 0}, showlegend=False)
    figure.add_scatter(x=forecast["ds"], y=forecast["yhat_lower"], line={"width": 0}, fill="tonexty",
                       fillcolor="rgba(6,17,171,0.12)", name="80% model interval")
    figure.add_scatter(x=forecast["ds"], y=forecast["yhat"], name="Prophet forecast", line={"color": "#0611ab"})
    figure.update_layout(xaxis_title="Date", yaxis_title=f"{label} ({units})", hovermode="x unified")
    st.plotly_chart(figure, alt=f"Historical {label.lower()} and Prophet's 80% model interval.")
    st.caption(ASSUMPTIONS)
    st.download_button("Download forecast CSV", forecast.to_csv(index=False), "prophet_forecast.csv", "text/csv")
