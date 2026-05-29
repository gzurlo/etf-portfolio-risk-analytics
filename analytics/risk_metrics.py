"""
Pure risk metric functions for ETF portfolio analysis.

Design contract
---------------
- No file I/O. All functions are stateless: DataFrames/Series in, values out.
- Returns are decimal fractions (0.01 == 1%).
- All multi-period metrics are annualised to 252 trading days unless noted.
- VaR and CVaR are returned as positive loss magnitudes.
- Functions accept pd.Series (single asset) or pd.DataFrame (multi-asset)
  and return float or pd.Series accordingly.
- NaN rows in inputs should be dropped before calling; functions dropna()
  internally only where needed for robustness.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Union

import numpy as np
import pandas as pd

ReturnInput = Union[pd.Series, pd.DataFrame]

# ─── Return computation ───────────────────────────────────────────────────────


def calculate_simple_returns(
    prices: pd.DataFrame | pd.Series,
) -> pd.DataFrame | pd.Series:
    """
    Simple (arithmetic) period returns: r_t = (P_t - P_{t-1}) / P_{t-1}.

    Standard for portfolio weighting, attribution, and most performance math.
    The first row is NaN and is dropped.
    """
    if isinstance(prices, pd.DataFrame) and prices.empty:
        return prices
    if isinstance(prices, pd.Series) and prices.empty:
        return prices
    return prices.pct_change().dropna()


def calculate_log_returns(
    prices: pd.DataFrame | pd.Series,
) -> pd.DataFrame | pd.Series:
    """
    Continuously compounded (log) returns: r_t = ln(P_t / P_{t-1}).

    Log returns are time-additive (sum across periods = log of total growth)
    and closer to normally distributed than simple returns, making them
    preferable for risk model inputs and volatility estimation.
    The first row is NaN and is dropped.
    """
    if isinstance(prices, pd.DataFrame) and prices.empty:
        return prices
    if isinstance(prices, pd.Series) and prices.empty:
        return prices
    return np.log(prices / prices.shift(1)).dropna()


def portfolio_returns(
    returns: pd.DataFrame,
    weights: dict | pd.Series,
) -> pd.Series:
    """
    Daily weighted portfolio return using simple (arithmetic) returns.

    Weights are reindexed to the return columns and renormalized to 1.0,
    so partial ticker subsets work without manual weight adjustment.
    A floating-point weight sum of 0.9999... is corrected automatically.
    """
    if isinstance(weights, dict):
        w = pd.Series(weights)
    else:
        w = weights.copy()
    w = w.reindex(returns.columns).fillna(0.0)
    total = w.sum()
    if total == 0:
        raise ValueError("All weights are zero after reindexing to return columns.")
    w = w / total
    result = (returns * w).sum(axis=1)
    result.name = "Portfolio"
    return result


def cumulative_returns(returns: ReturnInput) -> ReturnInput:
    """
    Compounded cumulative return from the first observation.

    C_t = (1 + r_1)(1 + r_2) ... (1 + r_t) - 1

    A value of 0.25 at date t means the portfolio has grown 25% since
    the start of the series. Used to plot wealth curves.
    """
    if isinstance(returns, pd.DataFrame) and returns.empty:
        return returns
    if isinstance(returns, pd.Series) and returns.empty:
        return returns
    return (1 + returns).cumprod() - 1


# ─── Performance metrics ──────────────────────────────────────────────────────


def annualized_return(
    returns: ReturnInput,
    periods_per_year: int = 252,
) -> float | pd.Series:
    """
    Compound Annual Growth Rate (CAGR): geometric mean annualised return.

    CAGR = (product of (1 + r_t)) ^ (252 / n) - 1

    Uses geometric compounding rather than arithmetic mean. The arithmetic
    mean overstates long-run growth because it ignores the compounding drag
    of volatility (e.g., +50% then -50% = -25% total, not 0%).
    """
    if isinstance(returns, pd.DataFrame):
        if returns.empty:
            return pd.Series(np.nan, index=returns.columns)
        n = len(returns)
        total_growth = (1 + returns).prod()
        return total_growth ** (periods_per_year / n) - 1
    else:
        r = returns.dropna()
        if r.empty:
            return np.nan
        n = len(r)
        total_growth = float((1 + r).prod())
        return total_growth ** (periods_per_year / n) - 1


def annualized_volatility(
    returns: ReturnInput,
    periods_per_year: int = 252,
) -> float | pd.Series:
    """
    Annualised standard deviation of daily returns: σ = σ_daily × √252.

    Volatility measures the dispersion of returns around their mean.
    A portfolio with 15% annual vol has returns that scatter roughly ±15%
    around the mean in one standard deviation, under a normal distribution.
    Higher vol = more uncertainty = more risk (and more potential reward).
    """
    if isinstance(returns, pd.DataFrame):
        if returns.empty:
            return pd.Series(np.nan, index=returns.columns)
        return returns.std() * np.sqrt(periods_per_year)
    else:
        r = returns.dropna()
        if r.empty:
            return np.nan
        return float(r.std()) * np.sqrt(periods_per_year)


def sharpe_ratio(
    returns: ReturnInput,
    risk_free_rate: float = 0.04,
    periods_per_year: int = 252,
) -> float | pd.Series:
    """
    Return earned per unit of total (up + down) volatility, net of the risk-free rate.

    Sharpe = (CAGR - risk_free_rate) / annualised_volatility

    A Sharpe > 1.0 is generally good; > 2.0 is excellent; < 0 means the
    investment underperformed cash on a risk-adjusted basis.
    Returns NaN when volatility is zero (returns never vary).
    """
    ann_ret = annualized_return(returns, periods_per_year)
    ann_vol = annualized_volatility(returns, periods_per_year)
    excess = ann_ret - risk_free_rate

    if isinstance(ann_vol, pd.Series):
        return excess / ann_vol.replace(0.0, np.nan)
    return (excess / ann_vol) if ann_vol != 0.0 else np.nan


def sortino_ratio(
    returns: ReturnInput,
    risk_free_rate: float = 0.04,
    periods_per_year: int = 252,
) -> float | pd.Series:
    """
    Return earned per unit of downside volatility, net of the risk-free rate.

    Sortino = (CAGR - risk_free_rate) / downside_deviation

    Downside deviation uses only negative-return observations in the
    standard deviation calculation. Upside volatility (good surprises) is
    not penalised. A higher Sortino than Sharpe implies the return
    distribution is positively skewed — more upside than downside.
    Returns NaN when there are no negative return observations.
    """
    def _sortino_1d(r: pd.Series) -> float:
        r = r.dropna()
        if r.empty:
            return np.nan
        ann_r = annualized_return(r, periods_per_year)
        downside = r[r < 0.0]
        if len(downside) == 0 or downside.std() == 0.0:
            return np.nan
        downside_dev = float(downside.std()) * np.sqrt(periods_per_year)
        return (ann_r - risk_free_rate) / downside_dev

    if isinstance(returns, pd.Series):
        return _sortino_1d(returns)
    return returns.apply(_sortino_1d)


# ─── Drawdown metrics ─────────────────────────────────────────────────────────


def drawdown_series(returns: ReturnInput) -> ReturnInput:
    """
    Percentage drawdown from the running historical peak at each date.

    DD_t = (Wealth_t - peak_t) / peak_t

    Always ≤ 0. A value of -0.20 means the portfolio is 20% below its
    highest prior value on that date. The series returns to zero each time
    wealth reaches a new all-time high.
    """
    if isinstance(returns, pd.DataFrame) and returns.empty:
        return returns
    if isinstance(returns, pd.Series) and returns.empty:
        return returns
    wealth = (1 + returns).cumprod()
    peak = wealth.cummax()
    return (wealth - peak) / peak


def max_drawdown(returns: ReturnInput) -> float | pd.Series:
    """
    Worst peak-to-trough loss over the full history: min(drawdown_series).

    MDD is always ≤ 0. A value of -0.34 means the portfolio once fell 34%
    from its high before recovering. It is the single most-cited downside
    risk measure in client-facing performance reports.
    Returns 0.0 if the wealth curve never declines.
    """
    dd = drawdown_series(returns)
    if isinstance(returns, pd.DataFrame):
        return dd.min()
    return float(dd.min())


def calmar_ratio(
    returns: ReturnInput,
    periods_per_year: int = 252,
) -> float | pd.Series:
    """
    Annualised return relative to the worst historical loss.

    Calmar = CAGR / |max_drawdown|

    A Calmar of 0.5 means you earn 50 bps of annual return for every 1%
    of maximum drawdown. Higher is better. Useful for comparing strategies
    with similar returns but very different worst-case loss profiles.
    Returns NaN when max drawdown is zero (no loss ever occurred).
    """
    ann_ret = annualized_return(returns, periods_per_year)
    mdd = max_drawdown(returns)

    if isinstance(mdd, pd.Series):
        abs_mdd = mdd.abs().replace(0.0, np.nan)
        return ann_ret / abs_mdd
    return (ann_ret / abs(mdd)) if mdd != 0.0 else np.nan


# ─── Tail risk metrics ────────────────────────────────────────────────────────


def historical_var(
    returns: ReturnInput,
    confidence: float = 0.95,
) -> float | pd.Series:
    """
    Historical Value at Risk at the given confidence level.

    VaR_95 = loss that is exceeded on only (1 - 0.95) = 5% of trading days.

    Computed via empirical quantile (no distribution assumed). Expressed as
    a positive loss: VaR of 0.012 means "we lose at least 1.2% on the worst
    5% of days." A necessary but incomplete tail-risk picture — it says
    nothing about how bad things get beyond the threshold.
    """
    if isinstance(returns, pd.DataFrame):
        if returns.empty:
            return pd.Series(np.nan, index=returns.columns)
        return -returns.quantile(1.0 - confidence)
    else:
        r = returns.dropna()
        if r.empty:
            return np.nan
        return float(-r.quantile(1.0 - confidence))


def conditional_var(
    returns: ReturnInput,
    confidence: float = 0.95,
) -> float | pd.Series:
    """
    Conditional VaR (Expected Shortfall) at the given confidence level.

    CVaR_95 = mean loss on the worst (1 - 0.95) = 5% of trading days.

    Always ≥ VaR. Answers: "given we're already having a very bad day, how
    bad is it on average?" CVaR captures tail shape that VaR ignores — a fat
    tail raises CVaR but not necessarily VaR. Expressed as a positive loss.
    Returns NaN if the tail contains no observations.
    """
    def _cvar_1d(r: pd.Series) -> float:
        r = r.dropna()
        if r.empty:
            return np.nan
        threshold = float(r.quantile(1.0 - confidence))
        tail = r[r <= threshold]
        return float(-tail.mean()) if len(tail) > 0 else np.nan

    if isinstance(returns, pd.Series):
        return _cvar_1d(returns)
    return returns.apply(_cvar_1d)


# ─── Portfolio structure ──────────────────────────────────────────────────────


def correlation_matrix(returns: pd.DataFrame) -> pd.DataFrame:
    """
    Pairwise Pearson correlation matrix of daily returns.

    Values range from -1 (perfect inverse) to +1 (perfect co-movement).
    A well-diversified portfolio shows low cross-asset correlations —
    especially between risk assets (equities) and defensive assets (bonds,
    gold). Correlations often spike toward 1.0 during market crises.
    Returns an empty DataFrame for non-DataFrame or empty input.
    """
    if not isinstance(returns, pd.DataFrame) or returns.empty:
        return pd.DataFrame()
    return returns.corr()


def rolling_volatility(
    returns: ReturnInput,
    window: int = 63,
    periods_per_year: int = 252,
) -> ReturnInput:
    """
    Rolling annualised volatility over a trailing window.

    Default window=63 trading days (≈ 1 quarter). Use window=21 for monthly.
    Rolling vol reveals volatility regimes: spikes during crises (COVID 2020,
    2022 rate hike cycle), compression during low-volatility expansions.
    The first (window - 1) rows are NaN.
    """
    return returns.rolling(window=window).std() * np.sqrt(periods_per_year)


def risk_contribution(
    returns: pd.DataFrame,
    weights: dict | pd.Series,
) -> pd.Series:
    """
    Component variance contribution of each asset to annualised portfolio variance.

    RC_i = w_i × (Σw)_i

    Where Σ is the annualised covariance matrix and w is the weight vector.
    The sum of all RC_i equals the total portfolio variance exactly.
    Divide by rc.sum() to get percentage contributions (sum to 1.0).

    Interpretation: an asset with RC_i = 0.4 × portfolio_var contributes
    40% of total risk regardless of how large or small its weight is.
    """
    if isinstance(weights, dict):
        w = pd.Series(weights)
    else:
        w = weights.copy()
    w = w.reindex(returns.columns).fillna(0.0)
    total = w.sum()
    if total == 0:
        raise ValueError("All weights are zero after reindexing to return columns.")
    w = w / total

    cov = returns.cov() * 252          # annualised covariance matrix
    sigma_w = cov @ w                  # marginal contribution vector: (Σw)_i
    rc = w * sigma_w                   # component contribution: w_i × (Σw)_i
    # rc.sum() == float(w @ cov @ w) == portfolio variance
    return rc


def stress_period_performance(
    returns: ReturnInput,
    stress_periods: dict[str, tuple[str, str]] | None = None,
) -> pd.DataFrame:
    """
    Total return, max drawdown, and annualised volatility for each stress period.

    stress_periods maps name → (start_date, end_date) strings.
    Defaults to config.STRESS_PERIODS when None.

    For a Series input (e.g., portfolio returns):
        Rows = period names
        Columns = [total_return, max_drawdown, ann_volatility, n_days]

    For a DataFrame input (e.g., per-ETF returns):
        Rows = period names
        Columns = {TICKER}_return, {TICKER}_max_dd, {TICKER}_vol per ticker,
                  plus n_days

    Date slicing uses .loc[start:end], which handles weekends and holidays
    gracefully — only actual trading days in the range are included.
    """
    if stress_periods is None:
        _root = Path(__file__).parent.parent
        sys.path.insert(0, str(_root))
        import config as _cfg
        stress_periods = _cfg.STRESS_PERIODS

    records: list[dict] = []

    for period_name, (start, end) in stress_periods.items():
        window = returns.loc[start:end]

        if isinstance(window, pd.DataFrame) and window.empty:
            records.append({"period": period_name, "n_days": 0})
            continue
        if isinstance(window, pd.Series) and window.empty:
            records.append({"period": period_name, "n_days": 0})
            continue

        if isinstance(window, pd.Series):
            records.append({
                "period":         period_name,
                "total_return":   float((1 + window).prod() - 1),
                "max_drawdown":   float(max_drawdown(window)),
                "ann_volatility": float(annualized_volatility(window)),
                "n_days":         len(window),
            })
        else:
            row: dict = {"period": period_name, "n_days": len(window)}
            total_rets = (1 + window).prod() - 1
            mdds = drawdown_series(window).min()
            vols = annualized_volatility(window)
            for col in window.columns:
                row[f"{col}_return"] = float(total_rets[col])
                row[f"{col}_max_dd"] = float(mdds[col])
                row[f"{col}_vol"]    = float(vols[col])
            records.append(row)

    return pd.DataFrame(records).set_index("period")


# ─── Smoke test ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    _root = Path(__file__).parent.parent
    sys.path.insert(0, str(_root))

    import config
    from data_agent import run

    data = run()

    port_ret    = data["portfolio_returns"]
    simple_ret  = data["simple_returns"]
    weights     = data["weights"]
    source      = data["source"]

    SEP = "=" * 62
    SUB = "─" * 54

    print(f"\n{SEP}")
    print(f"  Risk Metrics — {config.PROJECT_TITLE}")
    print(f"{SEP}")
    print(f"  Data source   : {source}")
    print(f"  Date range    : {simple_ret.index[0].date()} → {simple_ret.index[-1].date()}")
    print(f"  Trading days  : {len(simple_ret):,}")

    # ── Portfolio metrics ──────────────────────────────────────────────────────
    ann_ret  = annualized_return(port_ret)
    ann_vol  = annualized_volatility(port_ret)
    sharpe   = sharpe_ratio(port_ret)
    sortino  = sortino_ratio(port_ret)
    mdd      = max_drawdown(port_ret)
    calmar   = calmar_ratio(port_ret)
    var95    = historical_var(port_ret)
    cvar95   = conditional_var(port_ret)

    print(f"\n  ── Portfolio Metrics {SUB[:34]}")
    print(f"  Annualized Return (CAGR)  : {ann_ret:+.2%}")
    print(f"  Annualized Volatility     : {ann_vol:.2%}")
    print(f"  Sharpe Ratio              : {sharpe:.3f}")
    print(f"  Sortino Ratio             : {sortino:.3f}")
    print(f"  Max Drawdown              : {mdd:.2%}")
    print(f"  Calmar Ratio              : {calmar:.3f}")
    print(f"  Historical VaR  (95%)     : {var95:.2%}  daily")
    print(f"  Conditional VaR (95%)     : {cvar95:.2%}  daily")

    # ── Per-ETF comparison ─────────────────────────────────────────────────────
    print(f"\n  ── Per-ETF Metrics {SUB[:36]}")
    header = f"  {'Ticker':6s}  {'CAGR':>7s}  {'Vol':>7s}  {'Sharpe':>7s}  {'Sortino':>7s}  {'MDD':>7s}"
    print(header)
    print(f"  {'─'*6}  {'─'*7}  {'─'*7}  {'─'*7}  {'─'*7}  {'─'*7}")
    for tkr in config.TICKERS:
        r = simple_ret[tkr]
        print(
            f"  {tkr:6s}"
            f"  {annualized_return(r):>+6.1%} "
            f"  {annualized_volatility(r):>6.1%} "
            f"  {sharpe_ratio(r):>7.3f}"
            f"  {sortino_ratio(r):>7.3f}"
            f"  {max_drawdown(r):>6.1%} "
        )

    # ── Risk contribution ──────────────────────────────────────────────────────
    rc = risk_contribution(simple_ret, weights)
    port_var = rc.sum()
    pct = (rc / port_var * 100).sort_values(ascending=False)
    top_tkr = pct.idxmax()

    print(f"\n  ── Risk Contribution (% of portfolio variance) {SUB[:8]}")
    for tkr, pct_val in pct.items():
        bar = "█" * max(0, int(pct_val / 2))
        print(f"  {tkr:6s}  {pct_val:5.1f}%  {bar}")
    print(f"\n  Top risk contributor: {top_tkr} → {pct[top_tkr]:.1f}%")
    print(f"  Portfolio variance (annualised): {port_var:.6f}")

    # ── Stress periods ─────────────────────────────────────────────────────────
    stress_df = stress_period_performance(port_ret)
    etf_stress = stress_period_performance(simple_ret)

    print(f"\n  ── Stress Period Performance (Portfolio) {SUB[:14]}")
    for period, row in stress_df.iterrows():
        print(
            f"  {period:<22s}  "
            f"return={row.get('total_return', np.nan):>+7.2%}  "
            f"MDD={row.get('max_drawdown', np.nan):>7.2%}  "
            f"vol={row.get('ann_volatility', np.nan):>6.2%}  "
            f"days={int(row.get('n_days', 0))}"
        )

    print(f"\n  ── Stress Period Returns by ETF {SUB[:23]}")
    return_cols = [c for c in etf_stress.columns if c.endswith("_return")]
    tickers_in_stress = [c.replace("_return", "") for c in return_cols]
    hdr = f"  {'Period':<22s}" + "".join(f"  {t:>7s}" for t in tickers_in_stress)
    print(hdr)
    for period, row in etf_stress.iterrows():
        vals = "".join(f"  {row.get(f'{t}_return', np.nan):>+7.2%}" for t in tickers_in_stress)
        print(f"  {period:<22s}{vals}")

    print(f"\n{SEP}")
    print("  Smoke test passed.")
    print(f"{SEP}\n")
