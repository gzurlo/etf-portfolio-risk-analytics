"""
Data loading, caching, cleaning, and return computation.

Source priority:
  1. Local parquet cache (if fresh and --refresh not set)
  2. yfinance (primary online source)
  3. Stooq via pandas-datareader (fallback)
  4. Synthetic GBM (offline fallback — clearly flagged)
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

# Allow running this module directly from the project root
sys.path.insert(0, str(Path(__file__).parent.parent))
import config


# ─── Cache helpers ────────────────────────────────────────────────────────────

def _cache_path(ticker: str) -> Path:
    return config.CACHE_DIR / f"{ticker}.parquet"


def _cache_is_fresh(ticker: str) -> bool:
    path = _cache_path(ticker)
    if not path.exists():
        return False
    age = datetime.now() - datetime.fromtimestamp(path.stat().st_mtime)
    return age < timedelta(hours=config.CACHE_TTL_HOURS)


def _all_fresh(tickers: list[str]) -> bool:
    return all(_cache_is_fresh(t) for t in tickers)


def _load_cache(tickers: list[str]) -> Optional[pd.DataFrame]:
    frames: dict[str, pd.Series] = {}
    for ticker in tickers:
        path = _cache_path(ticker)
        if not path.exists():
            return None
        df = pd.read_parquet(path)
        frames[ticker] = df["Close"]
    prices = pd.DataFrame(frames)
    prices.index = pd.to_datetime(prices.index)
    prices.index.name = "Date"
    return prices


def _save_cache(prices: pd.DataFrame) -> None:
    config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    for ticker in prices.columns:
        row = prices[[ticker]].rename(columns={ticker: "Close"})
        row.to_parquet(_cache_path(ticker))


# ─── Download: yfinance ───────────────────────────────────────────────────────

def _download_yfinance(
    tickers: list[str], start: str, end: Optional[str]
) -> pd.DataFrame:
    import yfinance as yf

    end_arg = end or datetime.today().strftime("%Y-%m-%d")
    raw = yf.download(
        tickers,
        start=start,
        end=end_arg,
        auto_adjust=True,
        progress=False,
        threads=True,
    )

    if raw.empty:
        raise ValueError("yfinance returned an empty DataFrame")

    # Column structure differs by version and number of tickers requested
    if isinstance(raw.columns, pd.MultiIndex):
        level0 = raw.columns.get_level_values(0).unique().tolist()
        for field in ("Close", "Adj Close", "Price"):
            if field in level0:
                prices = raw[field].copy()
                break
        else:
            raise ValueError(
                f"No price column found in yfinance MultiIndex output. "
                f"Available: {level0}"
            )
    else:
        # Single ticker or legacy flat structure
        for field in ("Close", "Adj Close"):
            if field in raw.columns:
                name = tickers[0] if isinstance(tickers, list) else tickers
                prices = raw[[field]].rename(columns={field: name})
                break
        else:
            raise ValueError(
                f"No Close column in yfinance output. Got: {raw.columns.tolist()}"
            )

    if prices.empty or prices.isna().all().all():
        raise ValueError("yfinance returned all-NaN prices")

    prices.index = pd.to_datetime(prices.index)
    prices.index.name = "Date"

    missing = [t for t in tickers if t not in prices.columns]
    if missing:
        raise ValueError(f"yfinance missing tickers after download: {missing}")

    return prices[tickers]


# ─── Download: Stooq ─────────────────────────────────────────────────────────

def _download_stooq(
    tickers: list[str], start: str, end: Optional[str]
) -> pd.DataFrame:
    from pandas_datareader import data as pdr

    end_arg = end or datetime.today().strftime("%Y-%m-%d")
    frames: dict[str, pd.Series] = {}

    for ticker in tickers:
        stooq_ticker = ticker.lower() + ".us"
        df = pdr.DataReader(stooq_ticker, "stooq", start=start, end=end_arg)
        if df.empty:
            raise ValueError(f"Stooq returned empty data for {ticker}")
        # Stooq returns newest-first; sort ascending
        frames[ticker] = df["Close"].sort_index()

    prices = pd.DataFrame(frames)
    prices.index = pd.to_datetime(prices.index)
    prices.index.name = "Date"
    prices.sort_index(inplace=True)
    return prices


# ─── Fallback: synthetic GBM ─────────────────────────────────────────────────

# Approximate (mu, sigma) per asset class — used only when online sources fail
_SYNTHETIC_PARAMS: dict[str, tuple[float, float]] = {
    "SPY": (0.10, 0.18),
    "QQQ": (0.14, 0.22),
    "IWM": (0.09, 0.22),
    "AGG": (0.03, 0.05),
    "GLD": (0.06, 0.15),
    "VNQ": (0.08, 0.20),
    "EFA": (0.07, 0.17),
}
_DEFAULT_PARAMS = (0.08, 0.18)


def _generate_synthetic(
    tickers: list[str], start: str, end: Optional[str]
) -> pd.DataFrame:
    end_arg = end or datetime.today().strftime("%Y-%m-%d")
    dates = pd.bdate_range(start=start, end=end_arg)
    n = len(dates)
    rng = np.random.default_rng(42)

    series: dict[str, np.ndarray] = {}
    for ticker in tickers:
        mu, sigma = _SYNTHETIC_PARAMS.get(ticker, _DEFAULT_PARAMS)
        daily_drift = (mu - 0.5 * sigma**2) / config.TRADING_DAYS
        daily_vol = sigma / np.sqrt(config.TRADING_DAYS)
        log_returns = rng.normal(daily_drift, daily_vol, n)
        series[ticker] = 100.0 * np.exp(np.cumsum(log_returns))

    df = pd.DataFrame(series, index=dates)
    df.index.name = "Date"
    return df


# ─── Cleaning ─────────────────────────────────────────────────────────────────

def _clean(prices: pd.DataFrame) -> pd.DataFrame:
    """Forward-fill intra-series gaps, then drop rows with any remaining NaN."""
    prices = prices.ffill()
    prices = prices.dropna(how="any")
    return prices


# ─── Public API ───────────────────────────────────────────────────────────────

def load_prices(
    tickers: list[str] | None = None,
    start: str | None = None,
    end: str | None = None,
    refresh: bool = False,
) -> tuple[pd.DataFrame, str]:
    """
    Load adjusted close prices.

    Returns
    -------
    prices : pd.DataFrame
        Date-indexed DataFrame of adjusted close prices, one column per ticker.
    source : str
        One of 'cache', 'yfinance', 'stooq', 'synthetic'.
    """
    tickers = tickers or config.TICKERS
    start = start or config.START_DATE
    end = end or config.END_DATE

    # 1. Cache
    if not refresh and _all_fresh(tickers):
        cached = _load_cache(tickers)
        if cached is not None and not cached.empty:
            print(f"[pipeline] source=cache  rows={len(cached):,}  "
                  f"range={cached.index[0].date()} → {cached.index[-1].date()}")
            return _clean(cached), "cache"

    # 2. yfinance
    try:
        prices = _download_yfinance(tickers, start, end)
        _save_cache(prices)
        print(f"[pipeline] source=yfinance  rows={len(prices):,}  "
              f"range={prices.index[0].date()} → {prices.index[-1].date()}")
        return _clean(prices), "yfinance"
    except Exception as exc:
        print(f"[pipeline] yfinance failed — {exc}")

    # 3. Stooq
    try:
        prices = _download_stooq(tickers, start, end)
        _save_cache(prices)
        print(f"[pipeline] source=stooq  rows={len(prices):,}  "
              f"range={prices.index[0].date()} → {prices.index[-1].date()}")
        return _clean(prices), "stooq"
    except Exception as exc:
        print(f"[pipeline] Stooq failed — {exc}")

    # 4. Synthetic
    print("[pipeline] WARNING: both online sources failed — using synthetic GBM data")
    prices = _generate_synthetic(tickers, start, end)
    return _clean(prices), "synthetic"


def compute_returns(
    prices: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Compute simple and log returns from a price DataFrame.

    Returns
    -------
    simple_returns : pd.DataFrame   pct_change, NaN row dropped
    log_returns    : pd.DataFrame   ln(P_t / P_{t-1}), NaN row dropped
    """
    simple = prices.pct_change().dropna()
    log_ret = np.log(prices / prices.shift(1)).dropna()
    return simple, log_ret


def compute_portfolio_returns(
    simple_returns: pd.DataFrame,
    weights: dict[str, float] | None = None,
) -> pd.Series:
    """
    Weighted daily portfolio return using simple (arithmetic) returns.

    Weights are re-normalised to 1.0 after reindexing, so partial ticker
    sets work without manual weight adjustment.
    """
    weights = weights or config.WEIGHTS
    w = pd.Series(weights).reindex(simple_returns.columns).fillna(0.0)
    w = w / w.sum()
    port = (simple_returns * w).sum(axis=1)
    port.name = "Portfolio"
    return port


def save_processed(
    prices: pd.DataFrame,
    simple_returns: pd.DataFrame,
    log_returns: pd.DataFrame,
    portfolio_returns: pd.Series,
) -> None:
    """Persist all processed DataFrames to data/processed/ as Parquet."""
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    prices.to_parquet(config.PROCESSED_DIR / "prices.parquet")
    simple_returns.to_parquet(config.PROCESSED_DIR / "simple_returns.parquet")
    log_returns.to_parquet(config.PROCESSED_DIR / "log_returns.parquet")
    portfolio_returns.to_frame().to_parquet(
        config.PROCESSED_DIR / "portfolio_returns.parquet"
    )
    print(f"[pipeline] processed data saved → {config.PROCESSED_DIR}")
