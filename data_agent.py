"""
Orchestrates the full data pipeline and returns a ready-to-use data dictionary.

Typical usage (as a module):
    from data_agent import run
    data = run()
    prices                      = data["prices"]
    simple_returns              = data["simple_returns"]
    log_returns                 = data["log_returns"]
    portfolio_returns           = data["portfolio_returns"]
    cumulative_returns          = data["cumulative_returns"]
    portfolio_cumulative_returns = data["portfolio_cumulative_returns"]
    weights                     = data["weights"]
    source                      = data["source"]
"""
from __future__ import annotations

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
from analytics.risk_metrics import cumulative_returns as _cumulative_returns


def run(refresh: bool = False) -> dict:
    """
    Execute the full data pipeline.

    Parameters
    ----------
    refresh : bool
        If True, bypass the cache and re-download from online sources.

    Returns
    -------
    dict with keys:
        prices, simple_returns, log_returns, portfolio_returns,
        cumulative_returns, portfolio_cumulative_returns, weights, source
    """
    prices, source = load_prices(refresh=refresh)
    simple_returns, log_returns = compute_returns(prices)
    portfolio_returns = compute_portfolio_returns(simple_returns)
    save_processed(prices, simple_returns, log_returns, portfolio_returns)

    return {
        "prices":                       prices,
        "simple_returns":               simple_returns,
        "log_returns":                  log_returns,
        "portfolio_returns":            portfolio_returns,
        "cumulative_returns":           _cumulative_returns(simple_returns),
        "portfolio_cumulative_returns": _cumulative_returns(portfolio_returns),
        "weights":                      config.WEIGHTS,
        "source":                       source,
    }


if __name__ == "__main__":
    data = run()

    prices = data["prices"]
    simple_returns = data["simple_returns"]
    portfolio_returns = data["portfolio_returns"]

    # ── Smoke test output ──────────────────────────────────────────────────────
    print(f"\n{'='*62}")
    print(f"  Smoke Test — {config.PROJECT_TITLE}")
    print(f"{'='*62}")
    print(f"  Source             : {data['source']}")
    print(f"  Price rows         : {len(prices):,}")
    print(f"  Date range         : {prices.index[0].date()} → {prices.index[-1].date()}")
    print(f"  ETFs               : {', '.join(prices.columns.tolist())}")
    print(f"  Return rows        : {len(simple_returns):,}")
    print(f"  Portfolio obs.     : {len(portfolio_returns):,}")
    print(f"  NaN in prices      : {prices.isna().sum().sum()}")
    print(f"  NaN in returns     : {simple_returns.isna().sum().sum()}")
    print(f"  Weights sum        : {sum(config.WEIGHTS.values()):.2f}")

    import numpy as np

    ann_vol = simple_returns.std() * np.sqrt(config.TRADING_DAYS) * 100
    port_vol = portfolio_returns.std() * np.sqrt(config.TRADING_DAYS) * 100

    print(f"\n  Annualized Volatility (%):")
    for ticker, vol in ann_vol.items():
        bar = "█" * int(vol / 2)
        print(f"    {ticker:6s}  {vol:5.1f}%  {bar}")
    print(f"    {'PORT':6s}  {port_vol:5.1f}%  (weighted portfolio)")

    ann_ret = (
        (1 + simple_returns).prod() ** (config.TRADING_DAYS / len(simple_returns)) - 1
    ) * 100
    port_ann_ret = (
        (1 + portfolio_returns).prod()
        ** (config.TRADING_DAYS / len(portfolio_returns))
        - 1
    ) * 100

    print(f"\n  Annualized Return (CAGR %):")
    for ticker, ret in ann_ret.items():
        sign = "+" if ret >= 0 else ""
        print(f"    {ticker:6s}  {sign}{ret:.1f}%")
    print(f"    {'PORT':6s}  {'+' if port_ann_ret >= 0 else ''}{port_ann_ret:.1f}%")

    print(f"\n{'='*62}")
    print("  Smoke test passed.")
    print(f"{'='*62}\n")
