"""
CLI entry point: download, cache, and validate ETF price data.

Usage
-----
python setup_data.py            # load from cache if fresh, else download
python setup_data.py --refresh  # force re-download from online source
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import config
from analytics.pipeline import (
    compute_portfolio_returns,
    compute_returns,
    load_prices,
    save_processed,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Download and cache ETF price data for the portfolio."
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Force re-download, ignoring any existing cache.",
    )
    args = parser.parse_args()

    print(f"\n{'='*62}")
    print(f"  {config.PROJECT_TITLE}")
    print(f"  {config.PROJECT_SUBTITLE}")
    print(f"{'='*62}")
    print(f"  Tickers : {', '.join(config.TICKERS)}")
    print(f"  Start   : {config.START_DATE}")
    print(f"  End     : {config.END_DATE or 'today'}")
    print(f"  Refresh : {args.refresh}")
    print(f"{'='*62}\n")

    prices, source = load_prices(refresh=args.refresh)

    simple_returns, log_returns = compute_returns(prices)
    portfolio_returns = compute_portfolio_returns(simple_returns)
    save_processed(prices, simple_returns, log_returns, portfolio_returns)

    print(f"\n{'─'*62}")
    print(f"  Source          : {source}")
    print(f"  Price rows      : {len(prices):,}")
    print(f"  Date range      : {prices.index[0].date()} → {prices.index[-1].date()}")
    print(f"  Tickers loaded  : {', '.join(prices.columns.tolist())}")
    print(f"  Return rows     : {len(simple_returns):,}")
    print(f"  NaN in prices   : {prices.isna().sum().sum()}")
    print(f"  NaN in returns  : {simple_returns.isna().sum().sum()}")
    print(f"  Weights sum     : {sum(config.WEIGHTS.values()):.2f}")
    print(f"{'─'*62}")
    print("  Done.\n")


if __name__ == "__main__":
    main()
