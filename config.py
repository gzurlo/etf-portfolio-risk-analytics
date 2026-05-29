"""
Central configuration for ETF Portfolio Risk Analytics.
All tunable constants live here; nothing else imports them transitively.
"""
from pathlib import Path

PROJECT_TITLE = "ETF Portfolio Risk Analytics"
PROJECT_SUBTITLE = (
    "Volatility, Drawdowns, Correlation, and Stress Testing for Portfolio Decisions"
)

# ─── Paths ────────────────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).parent

CACHE_DIR     = PROJECT_ROOT / "data" / "cache"
RAW_DIR       = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
IMAGES_DIR    = PROJECT_ROOT / "images"
NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"

# ─── Portfolio ────────────────────────────────────────────────────────────────

TICKERS = ["SPY", "QQQ", "IWM", "AGG", "GLD", "VNQ", "EFA"]

ETF_NAMES = {
    "SPY": "SPDR S&P 500 ETF",
    "QQQ": "Invesco NASDAQ-100 ETF",
    "IWM": "iShares Russell 2000 ETF",
    "AGG": "iShares Core U.S. Aggregate Bond ETF",
    "GLD": "SPDR Gold Shares",
    "VNQ": "Vanguard Real Estate ETF",
    "EFA": "iShares MSCI EAFE ETF",
}

WEIGHTS = {
    "SPY": 0.30,
    "QQQ": 0.15,
    "IWM": 0.10,
    "AGG": 0.20,
    "GLD": 0.10,
    "VNQ": 0.05,
    "EFA": 0.10,
}

# ─── Market parameters ────────────────────────────────────────────────────────

BENCHMARK      = "SPY"
START_DATE     = "2016-01-01"
END_DATE       = None           # None → today
RISK_FREE_RATE = 0.04           # 4% annual — T-bill proxy
TRADING_DAYS   = 252
PORTFOLIO_VALUE = 100_000       # notional $100 K for dollar-denominated metrics

# ─── Data pipeline ────────────────────────────────────────────────────────────

CACHE_TTL_HOURS = 24            # re-download if cache is older than this

# ─── Stress periods ───────────────────────────────────────────────────────────

STRESS_PERIODS = {
    "COVID Crash":       ("2020-02-19", "2020-03-23"),
    "2022 Bear Market":  ("2022-01-03", "2022-10-12"),
    "2018 Q4 Selloff":   ("2018-10-03", "2018-12-24"),
}
