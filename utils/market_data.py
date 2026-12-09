import os
from pathlib import Path

import numpy as np
import pandas as pd
import pandas_market_calendars as mcal
import requests
import streamlit as st
import yfinance as yf
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", encoding="utf-8-sig")

DEMO_SOURCE = "ESSEC Trading synthetic demo dataset"
LIVE_SOURCE = "Yahoo Finance via yfinance"
DEMO_WEIGHTS = {"DEMO-TECH": 0.45, "DEMO-CARE": 0.25, "DEMO-GRID": 0.20, "DEMO-BANK": 0.10}
DEMO_ASSETS = {
    "DEMO-TECH": {"company": "Atlas Software", "sector": "Technology"},
    "DEMO-CARE": {"company": "Harbor Health", "sector": "Healthcare"},
    "DEMO-GRID": {"company": "Northline Power", "sector": "Utilities"},
    "DEMO-BANK": {"company": "Meridian Bank", "sector": "Financial Services"},
}
MARKET_CALENDARS = {
    "NMS": "NASDAQ", "NGM": "NASDAQ", "NCM": "NASDAQ",
    "NYQ": "NYSE", "ASE": "NYSE", "PCX": "NYSE", "BTS": "NYSE",
    "PAR": "XPAR", "LSE": "LSE", "GER": "XETR", "MIL": "XMIL", "MCE": "XMAD",
}
DATA_METHOD = (
    "History uses market dates within the holdings' shared coverage window. Up to three missing "
    "rows per asset are carried forward from an earlier close. Longer gaps require another period or holding. "
    "When any exchange calendar is unavailable, the observed date union is used."
)


@st.cache_data(show_spinner=False)
def catalog():
    data = pd.read_csv(ROOT / "Data" / "data_trading.csv").dropna(subset=["Ticker", "Company"])
    return data[data["Ticker"] != "Ticker not found"].drop_duplicates(["Ticker", "Ind"])


def demo_prices():
    return pd.read_csv(ROOT / "Data" / "demo_prices.csv", index_col="Date", parse_dates=True)


@st.cache_data(ttl=3600, show_spinner=False)
def stock_history(ticker, period):
    stock = yf.Ticker(ticker)
    data = stock.history(period=period, auto_adjust=True, raise_errors=True, timeout=10)
    if data.empty:
        raise ValueError(f"No historical prices for {ticker}.")
    history = stock.history_metadata
    try:
        info = stock.get_info()
    except Exception:
        info = {}
    meta = {
        "company": info.get("longName") or info.get("shortName") or history.get("longName"),
        "sector": info.get("sector") or "Unknown",
        "currency": history.get("currency") or info.get("currency"),
        "calendar": MARKET_CALENDARS.get(history.get("exchangeName") or info.get("exchange")),
    }
    data.index = data.index.tz_localize(None).normalize()
    return data, meta, info


@st.cache_data(ttl=3600, show_spinner=False)
def fx_history(currency, period):
    data = yf.Ticker(f"{currency}USD=X").history(period=period, timeout=10, raise_errors=True)
    if data.empty:
        raise ValueError(f"No {currency} to USD exchange rate history.")
    fx = data["Close"]
    fx.index = fx.index.tz_localize(None).normalize()
    return fx.where(np.isfinite(fx) & fx.gt(0)).dropna()


def usd_close(close, currency, period):
    if currency == "USD":
        return close
    if not currency:
        raise ValueError("The quote currency is unavailable, so the portfolio cannot be valued in USD.")
    minor_units = {"GBp": "GBP", "GBX": "GBP", "ZAc": "ZAR", "ILA": "ILS"}
    fx = fx_history(minor_units.get(currency, currency), period)
    if fx.empty:
        raise ValueError(f"No {currency} to USD exchange rate history.")
    aligned = pd.merge_asof(
        close.sort_index().rename("close"), fx.sort_index().rename("fx"),
        left_index=True, right_index=True, direction="backward", tolerance=pd.Timedelta(days=5),
    )
    scale = 100 if currency in minor_units else 1
    return aligned["close"] * aligned["fx"] / scale


def market_prices(tickers, period):
    prices, assets = {}, {}
    names = catalog().drop_duplicates("Ticker").set_index("Ticker")["Company"]
    for ticker in tickers:
        history, meta, _ = stock_history(ticker, period)
        meta["company"] = meta["company"] or names.get(ticker) or ticker
        prices[ticker] = usd_close(history["Close"], meta["currency"], period)
        assets[ticker] = meta
    table = pd.DataFrame(prices)
    calendars = {meta["calendar"] for meta in assets.values()}
    if None not in calendars and not table.empty:
        dates = table.index
        start, end = dates.min(), dates.max()
        for name in sorted(calendars):
            dates = dates.union(mcal.get_calendar(name).schedule(start_date=start, end_date=end).index)
        table = table.reindex(dates)
    return table, assets


@st.cache_data(ttl=3600, show_spinner=False)
def reference_rate(as_of, demo):
    fallback = {
        "annual_rate": 0.02,
        "source": "Fixed 2% demo assumption" if demo else "Fixed 2% fallback, FRED observation unavailable",
        "observation_date": None,
        "reference_date": as_of,
    }
    api_key = os.getenv("FRED_API_KEY", "").strip()
    if demo or not api_key:
        return fallback
    try:
        response = requests.get(
            "https://api.stlouisfed.org/fred/series/observations",
            params={
                "series_id": "DGS10", "api_key": api_key, "file_type": "json",
                "observation_end": as_of, "sort_order": "desc", "limit": 10,
            },
            timeout=5,
        )
        response.raise_for_status()
        for row in response.json()["observations"]:
            if row["value"] != "." and np.isfinite(float(row["value"])):
                return {
                    "annual_rate": float(row["value"]) / 100,
                    "source": "FRED DGS10 (U.S. Treasury 10-year constant maturity)",
                    "observation_date": row["date"],
                    "reference_date": as_of,
                }
    except (requests.RequestException, ValueError, KeyError, TypeError):
        pass
    return fallback
