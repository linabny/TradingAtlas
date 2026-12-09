import argparse

from utils.market_data import ROOT, market_prices


def main():
    parser = argparse.ArgumentParser(description="Download adjusted Yahoo Finance closes in USD for local use.")
    parser.add_argument("tickers", nargs="+", help="Yahoo Finance ticker symbols")
    parser.add_argument("--period", default="1y", choices=["6mo", "1y", "2y", "5y"])
    args = parser.parse_args()
    tickers = list(dict.fromkeys(ticker.upper() for ticker in args.tickers))
    prices, _ = market_prices(tickers, args.period)
    destination = ROOT / "Data" / "local"
    destination.mkdir(exist_ok=True)
    file_path = destination / "yahoo_adjusted_usd.csv"
    prices.to_csv(file_path, index_label="Date")
    print(file_path)


if __name__ == "__main__":
    main()
