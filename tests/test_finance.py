"""
Offline unit tests for analytics/risk_metrics.py and supporting pipeline.

Design rules
------------
- No network calls. No yfinance. No Stooq.
- All inputs are small synthetic DataFrames/Series constructed in fixtures.
- DataAgent tests use monkeypatch to replace load_prices and save_processed.
- Floating-point comparisons use pytest.approx or explicit tolerances.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from analytics.risk_metrics import (
    annualized_return,
    annualized_volatility,
    calculate_log_returns,
    calculate_simple_returns,
    calmar_ratio,
    conditional_var,
    correlation_matrix,
    cumulative_returns,
    drawdown_series,
    historical_var,
    max_drawdown,
    portfolio_returns,
    risk_contribution,
    rolling_volatility,
    sharpe_ratio,
    sortino_ratio,
    stress_period_performance,
)


# ─── Fixtures ─────────────────────────────────────────────────────────────────


@pytest.fixture
def price_series():
    """
    Five prices for asset A.
    Simple returns are exactly [+10%, -10%, +10%, +10%].
      100 → 110 → 99 → 108.9 → 119.79
    """
    idx = pd.date_range("2023-01-02", periods=5, freq="B")
    return pd.Series([100.0, 110.0, 99.0, 108.9, 119.79], index=idx, name="A")


@pytest.fixture
def price_df():
    """
    Five prices for two assets (A, B).
    A returns: [+10%, -10%, +10%, +10%]
    B returns: [-5%, +10%, -4%, +10%]
    """
    idx = pd.date_range("2023-01-02", periods=5, freq="B")
    return pd.DataFrame(
        {
            "A": [100.0, 110.0, 99.0, 108.9, 119.79],
            "B": [200.0, 190.0, 209.0, 200.64, 220.704],
        },
        index=idx,
    )


@pytest.fixture
def returns_series(price_series):
    """Simple returns for A: [+10%, -10%, +10%, +10%] (4 rows)."""
    return calculate_simple_returns(price_series)


@pytest.fixture
def returns_df(price_df):
    """Simple returns DataFrame for A and B (4 rows × 2 cols)."""
    return calculate_simple_returns(price_df)


@pytest.fixture
def weights_ab():
    return {"A": 0.60, "B": 0.40}


@pytest.fixture
def drawdown_prices():
    """
    Six prices with a known worst drawdown.
    Path: 100 → 120 (new peak) → 90 (trough) → recovery → 95 → 130 (new ATH)
    MDD = (90 - 120) / 120 = -0.25
    """
    idx = pd.date_range("2023-01-02", periods=6, freq="B")
    return pd.Series([100.0, 120.0, 90.0, 110.0, 95.0, 130.0], index=idx, name="X")


@pytest.fixture
def all_positive_returns():
    """Return series with no negative observations."""
    idx = pd.date_range("2023-01-02", periods=6, freq="B")
    return pd.Series([0.01, 0.02, 0.015, 0.005, 0.03, 0.01], index=idx)


@pytest.fixture
def long_returns():
    """200-day return series anchored to 2022 for stress period tests."""
    idx = pd.date_range("2022-01-03", periods=200, freq="B")
    rng = np.random.default_rng(0)
    return pd.Series(rng.normal(0.0005, 0.01, 200), index=idx)


# ─── calculate_simple_returns ─────────────────────────────────────────────────


def test_simple_returns_drops_first_row(price_series):
    result = calculate_simple_returns(price_series)
    assert len(result) == len(price_series) - 1


def test_simple_returns_first_value_correct(price_series):
    result = calculate_simple_returns(price_series)
    expected = (110.0 - 100.0) / 100.0
    assert abs(float(result.iloc[0]) - expected) < 1e-10


def test_simple_returns_negative_for_price_decline(price_series):
    result = calculate_simple_returns(price_series)
    # Index 1: 99 < 110, so return is negative
    assert float(result.iloc[1]) < 0.0


def test_simple_returns_df_shape(price_df):
    result = calculate_simple_returns(price_df)
    assert result.shape == (len(price_df) - 1, len(price_df.columns))


def test_simple_returns_empty_series_returns_empty():
    empty = pd.Series(dtype=float)
    result = calculate_simple_returns(empty)
    assert result.empty


# ─── calculate_log_returns ────────────────────────────────────────────────────


def test_log_returns_drops_first_row(price_series):
    result = calculate_log_returns(price_series)
    assert len(result) == len(price_series) - 1


def test_log_returns_time_additive(price_series):
    """Sum of log returns must equal log(P_last / P_first) (time-additivity)."""
    result = calculate_log_returns(price_series)
    expected_sum = np.log(price_series.iloc[-1] / price_series.iloc[0])
    assert abs(float(result.sum()) - expected_sum) < 1e-10


def test_log_returns_negative_for_price_decline(price_series):
    result = calculate_log_returns(price_series)
    assert float(result.iloc[1]) < 0.0


def test_log_returns_empty_series_returns_empty():
    empty = pd.Series(dtype=float)
    result = calculate_log_returns(empty)
    assert result.empty


# ─── portfolio_returns ────────────────────────────────────────────────────────


def test_portfolio_returns_weighted_dot_product(returns_df, weights_ab):
    result = portfolio_returns(returns_df, weights_ab)
    # Row 0: A=+10%, B=-5%  → 0.10*0.60 + (-0.05)*0.40 = 0.040
    # Row 3: A=+10%, B=+10% → 0.10*0.60 + 0.10*0.40    = 0.100
    assert abs(float(result.iloc[0]) - 0.040) < 1e-10
    assert abs(float(result.iloc[3]) - 0.100) < 1e-10


def test_portfolio_returns_weights_are_normalized(returns_df):
    """Weights that don't sum to 1.0 are normalized automatically."""
    w_exact = {"A": 0.60, "B": 0.40}
    w_scaled = {"A": 6.0, "B": 4.0}   # ×10, same ratio
    result_exact = portfolio_returns(returns_df, w_exact)
    result_scaled = portfolio_returns(returns_df, w_scaled)
    pd.testing.assert_series_equal(result_exact, result_scaled)


def test_portfolio_returns_output_named_portfolio(returns_df, weights_ab):
    result = portfolio_returns(returns_df, weights_ab)
    assert result.name == "Portfolio"


# ─── cumulative_returns ───────────────────────────────────────────────────────


def test_cumulative_returns_first_value_equals_first_return(returns_series):
    cum = cumulative_returns(returns_series)
    assert abs(float(cum.iloc[0]) - float(returns_series.iloc[0])) < 1e-10


def test_cumulative_returns_monotone_for_all_positive(all_positive_returns):
    cum = cumulative_returns(all_positive_returns)
    diffs = cum.diff().dropna()
    assert (diffs > 0).all()


def test_cumulative_returns_compounds_not_adds(returns_series):
    """
    returns_series = [+10%, -10%, +10%, +10%]
    Additive total  = +20%
    Compounded total = 1.10*0.90*1.10*1.10 - 1 = 0.1979
    """
    cum = cumulative_returns(returns_series)
    compounded = float(cum.iloc[-1])
    assert abs(compounded - 0.1979) < 1e-6
    assert abs(compounded - 0.20) > 0.001  # not additive


def test_cumulative_returns_empty_returns_empty():
    empty = pd.Series(dtype=float)
    result = cumulative_returns(empty)
    assert result.empty


# ─── annualized_return ────────────────────────────────────────────────────────


def test_annualized_return_matches_formula(returns_series):
    n = len(returns_series)
    product = float((1 + returns_series).prod())
    expected = product ** (252 / n) - 1
    result = annualized_return(returns_series)
    assert abs(result - expected) < 1e-10


def test_annualized_return_empty_series_returns_nan():
    result = annualized_return(pd.Series(dtype=float))
    assert np.isnan(result)


def test_annualized_return_dataframe_returns_series(returns_df):
    result = annualized_return(returns_df)
    assert isinstance(result, pd.Series)
    assert list(result.index) == list(returns_df.columns)


# ─── annualized_volatility ────────────────────────────────────────────────────


def test_annualized_volatility_matches_formula(returns_series):
    expected = float(returns_series.std()) * np.sqrt(252)
    result = annualized_volatility(returns_series)
    assert abs(result - expected) < 1e-10


def test_annualized_volatility_empty_series_returns_nan():
    result = annualized_volatility(pd.Series(dtype=float))
    assert np.isnan(result)


def test_annualized_volatility_dataframe_returns_series(returns_df):
    result = annualized_volatility(returns_df)
    assert isinstance(result, pd.Series)
    assert list(result.index) == list(returns_df.columns)


# ─── sharpe_ratio ─────────────────────────────────────────────────────────────


def test_sharpe_ratio_matches_formula(returns_series):
    ann_r = annualized_return(returns_series)
    ann_v = annualized_volatility(returns_series)
    rf = 0.0
    expected = (ann_r - rf) / ann_v
    result = sharpe_ratio(returns_series, risk_free_rate=rf)
    assert abs(result - expected) < 1e-10


def test_sharpe_ratio_positive_when_excess_return_positive(all_positive_returns):
    result = sharpe_ratio(all_positive_returns, risk_free_rate=0.0)
    assert result > 0.0


def test_sharpe_ratio_nan_when_volatility_is_zero():
    """Constant zero returns → exactly zero vol → Sharpe is undefined (NaN).
    Note: [0.001]*10 has floating-point std ~2e-19 (not exactly 0). Use 0.0.
    """
    constant = pd.Series([0.0] * 10)
    result = sharpe_ratio(constant)
    assert np.isnan(result)


# ─── sortino_ratio ────────────────────────────────────────────────────────────


def test_sortino_ratio_nan_when_no_downside_returns(all_positive_returns):
    result = sortino_ratio(all_positive_returns)
    assert np.isnan(result)


def test_sortino_ratio_finite_with_mixed_returns():
    """Returns with multiple negative values should yield a finite Sortino ratio.
    Sortino requires ≥2 negative observations for a valid downside std (ddof=1).
    """
    idx = pd.date_range("2023-01-02", periods=8, freq="B")
    r = pd.Series([0.05, -0.02, 0.03, -0.01, 0.04, -0.015, 0.02, 0.01], index=idx)
    result = sortino_ratio(r)
    assert np.isfinite(result)


def test_sortino_ratio_greater_than_sharpe_for_upside_skewed_returns():
    """
    Right-skewed returns (large positives, small negatives):
    downside_dev < ann_vol → Sortino denominator < Sharpe denominator
    → Sortino > Sharpe (same numerator).
    """
    idx = pd.date_range("2023-01-02", periods=8, freq="B")
    r = pd.Series([0.05, 0.10, -0.01, -0.02, 0.03, 0.08, 0.04, 0.06], index=idx)
    assert sortino_ratio(r) > sharpe_ratio(r)


# ─── drawdown_series and max_drawdown ─────────────────────────────────────────


def test_drawdown_series_always_nonpositive(returns_series):
    dd = drawdown_series(returns_series)
    assert (dd <= 0.0).all()


def test_drawdown_series_recovers_to_zero_at_new_all_time_high(drawdown_prices):
    """Price path ends at 130, a new ATH → drawdown is exactly 0 at last row."""
    r = calculate_simple_returns(drawdown_prices)
    dd = drawdown_series(r)
    assert abs(float(dd.iloc[-1])) < 1e-10


def test_max_drawdown_known_value(drawdown_prices):
    """
    Peak = 120, trough = 90.
    MDD = (90 - 120) / 120 = -0.25 exactly.
    """
    r = calculate_simple_returns(drawdown_prices)
    result = max_drawdown(r)
    assert abs(result - (-0.25)) < 1e-10


def test_max_drawdown_zero_for_all_positive_returns(all_positive_returns):
    result = max_drawdown(all_positive_returns)
    assert result == pytest.approx(0.0, abs=1e-10)


def test_max_drawdown_dataframe_returns_series(returns_df):
    result = max_drawdown(returns_df)
    assert isinstance(result, pd.Series)
    assert (result <= 0.0).all()


# ─── calmar_ratio ─────────────────────────────────────────────────────────────


def test_calmar_ratio_nan_when_no_drawdown(all_positive_returns):
    """Zero max drawdown → undefined Calmar (returns NaN)."""
    result = calmar_ratio(all_positive_returns)
    assert np.isnan(result)


def test_calmar_ratio_positive_for_positive_cagr_and_negative_mdd(returns_series):
    """Positive CAGR / positive |MDD| → positive Calmar."""
    result = calmar_ratio(returns_series)
    assert np.isfinite(result) and result > 0.0


# ─── historical_var and conditional_var ───────────────────────────────────────


def test_historical_var_is_positive_loss_magnitude(returns_series):
    result = historical_var(returns_series, confidence=0.95)
    assert result > 0.0


def test_historical_var_matches_negative_quantile(returns_series):
    expected = -float(returns_series.quantile(0.05))
    result = historical_var(returns_series, confidence=0.95)
    assert abs(result - expected) < 1e-10


def test_conditional_var_geq_historical_var(returns_series):
    var = historical_var(returns_series, confidence=0.95)
    cvar = conditional_var(returns_series, confidence=0.95)
    assert cvar >= var - 1e-10


def test_var_stricter_confidence_gives_larger_or_equal_var(returns_series):
    """99% VaR must be ≥ 95% VaR (stricter threshold → larger loss captured)."""
    var95 = historical_var(returns_series, confidence=0.95)
    var99 = historical_var(returns_series, confidence=0.99)
    assert var99 >= var95 - 1e-10


def test_conditional_var_uses_tail_mean():
    """CVaR should equal the mean of the returns that fall at or below the VaR threshold."""
    rng = np.random.default_rng(42)
    r = pd.Series(rng.normal(0, 0.01, 200))
    confidence = 0.95
    threshold = float(r.quantile(1 - confidence))
    tail = r[r <= threshold]
    expected_cvar = float(-tail.mean())
    result = conditional_var(r, confidence=confidence)
    assert abs(result - expected_cvar) < 1e-10


# ─── correlation_matrix ───────────────────────────────────────────────────────


def test_correlation_matrix_shape(returns_df):
    corr = correlation_matrix(returns_df)
    n = returns_df.shape[1]
    assert corr.shape == (n, n)


def test_correlation_matrix_diagonal_is_one(returns_df):
    corr = correlation_matrix(returns_df)
    for col in corr.columns:
        assert abs(corr.loc[col, col] - 1.0) < 1e-10


def test_correlation_matrix_is_symmetric(returns_df):
    corr = correlation_matrix(returns_df)
    pd.testing.assert_frame_equal(corr, corr.T)


def test_correlation_matrix_returns_empty_for_series_input(returns_series):
    result = correlation_matrix(returns_series)
    assert isinstance(result, pd.DataFrame) and result.empty


# ─── rolling_volatility ───────────────────────────────────────────────────────


def test_rolling_volatility_leading_rows_are_nan(returns_series):
    window = 3
    result = rolling_volatility(returns_series, window=window, periods_per_year=252)
    # First (window - 1) = 2 rows must be NaN
    assert result.isna().sum() == window - 1


def test_rolling_volatility_first_valid_value_correct(returns_series):
    window = 3
    result = rolling_volatility(returns_series, window=window, periods_per_year=252)
    first_valid = result.dropna().iloc[0]
    manual = float(returns_series.iloc[:window].std()) * np.sqrt(252)
    assert abs(first_valid - manual) < 1e-10


# ─── risk_contribution ────────────────────────────────────────────────────────


def test_risk_contribution_sums_to_portfolio_variance(returns_df, weights_ab):
    rc = risk_contribution(returns_df, weights_ab)
    rc_sum = float(rc.sum())

    # Independent calculation: w' Σ w (annualised)
    w = pd.Series(weights_ab).reindex(returns_df.columns).fillna(0.0)
    w = w / w.sum()
    cov = returns_df.cov() * 252
    expected_var = float(w @ cov @ w)

    assert abs(rc_sum - expected_var) < 1e-12


def test_risk_contribution_all_nonnegative_for_positively_correlated_assets():
    """
    For assets that all move in the same direction, every risk contribution
    is non-negative. Negatively correlated assets can have negative RC (valid
    hedge behaviour) — that case is tested implicitly by the sum-to-variance test.
    """
    idx = pd.date_range("2023-01-02", periods=6, freq="B")
    r = pd.DataFrame(
        {
            "A": [0.01, -0.02, 0.03, -0.01, 0.02, 0.015],
            "B": [0.02, -0.03, 0.04, -0.02, 0.03, 0.010],
        },
        index=idx,
    )
    rc = risk_contribution(r, {"A": 0.60, "B": 0.40})
    assert (rc >= -1e-12).all()  # tolerance for floating-point rounding


def test_risk_contribution_weights_normalized_automatically(returns_df):
    """Unnormalized weights that have the same ratio produce identical contributions."""
    w_norm = {"A": 0.60, "B": 0.40}
    w_scale = {"A": 3.0, "B": 2.0}
    rc_norm = risk_contribution(returns_df, w_norm)
    rc_scale = risk_contribution(returns_df, w_scale)
    pd.testing.assert_series_equal(rc_norm, rc_scale)


# ─── stress_period_performance ────────────────────────────────────────────────


def test_stress_period_n_days_matches_actual_slice(long_returns):
    stress = {"2022-Q1 Stress": ("2022-01-15", "2022-03-31")}
    result = stress_period_performance(long_returns, stress_periods=stress)

    window = long_returns.loc["2022-01-15":"2022-03-31"]
    assert int(result.loc["2022-Q1 Stress", "n_days"]) == len(window)


def test_stress_period_series_has_expected_columns(long_returns):
    stress = {"Test": ("2022-01-15", "2022-02-28")}
    result = stress_period_performance(long_returns, stress_periods=stress)
    for col in ("total_return", "max_drawdown", "ann_volatility", "n_days"):
        assert col in result.columns


def test_stress_period_empty_window_gives_zero_days(long_returns):
    """A period entirely outside the series → n_days = 0."""
    stress = {"Far Future": ("2030-01-01", "2030-12-31")}
    result = stress_period_performance(long_returns, stress_periods=stress)
    assert int(result.loc["Far Future", "n_days"]) == 0


def test_stress_period_total_return_sign_correct(long_returns):
    """Total return for a period of all-constant positive returns should be positive."""
    idx = pd.date_range("2024-01-02", periods=20, freq="B")
    r = pd.Series([0.005] * 20, index=idx)
    stress = {"Positive Period": ("2024-01-02", "2024-01-31")}
    result = stress_period_performance(r, stress_periods=stress)
    assert float(result.loc["Positive Period", "total_return"]) > 0.0


# ─── Pipeline (offline pure functions) ───────────────────────────────────────


def test_pipeline_compute_returns_shape_and_no_nan(price_df):
    from analytics.pipeline import compute_returns
    simple, log_ret = compute_returns(price_df)
    assert simple.shape == (len(price_df) - 1, price_df.shape[1])
    assert simple.isna().sum().sum() == 0
    assert log_ret.isna().sum().sum() == 0


def test_pipeline_clean_forward_fills_mid_series_nan():
    from analytics.pipeline import _clean
    idx = pd.date_range("2023-01-02", periods=5, freq="B")
    prices = pd.DataFrame(
        {"A": [100.0, np.nan, 102.0, 103.0, 104.0],
         "B": [50.0,  51.0,  np.nan, 53.0, 54.0]},
        index=idx,
    )
    cleaned = _clean(prices)
    # NaN at A[1] → forward-filled with 100.0
    assert cleaned.loc[idx[1], "A"] == pytest.approx(100.0)
    # NaN at B[2] → forward-filled with 51.0
    assert cleaned.loc[idx[2], "B"] == pytest.approx(51.0)
    assert cleaned.isna().sum().sum() == 0


# ─── DataAgent integration (monkeypatched — no network, no disk I/O) ─────────


def _make_fake_prices():
    import config
    idx = pd.date_range("2023-01-02", periods=10, freq="B")
    return pd.DataFrame(
        {t: [float(100 + i) for i in range(10)] for t in config.TICKERS},
        index=idx,
    )


def test_data_agent_returns_cumulative_returns_key(monkeypatch):
    import data_agent

    fake = _make_fake_prices()
    monkeypatch.setattr(data_agent, "load_prices", lambda *a, **kw: (fake, "synthetic"))
    monkeypatch.setattr(data_agent, "save_processed", lambda *a, **kw: None)

    result = data_agent.run()
    assert "cumulative_returns" in result


def test_data_agent_returns_portfolio_cumulative_returns_key(monkeypatch):
    import data_agent

    fake = _make_fake_prices()
    monkeypatch.setattr(data_agent, "load_prices", lambda *a, **kw: (fake, "synthetic"))
    monkeypatch.setattr(data_agent, "save_processed", lambda *a, **kw: None)

    result = data_agent.run()
    assert "portfolio_cumulative_returns" in result


def test_data_agent_cumulative_returns_shape_matches_returns(monkeypatch):
    import data_agent

    fake = _make_fake_prices()
    monkeypatch.setattr(data_agent, "load_prices", lambda *a, **kw: (fake, "synthetic"))
    monkeypatch.setattr(data_agent, "save_processed", lambda *a, **kw: None)

    result = data_agent.run()
    assert result["cumulative_returns"].shape == result["simple_returns"].shape


def test_data_agent_portfolio_cumulative_returns_is_series(monkeypatch):
    import data_agent

    fake = _make_fake_prices()
    monkeypatch.setattr(data_agent, "load_prices", lambda *a, **kw: (fake, "synthetic"))
    monkeypatch.setattr(data_agent, "save_processed", lambda *a, **kw: None)

    result = data_agent.run()
    assert isinstance(result["portfolio_cumulative_returns"], pd.Series)


def test_data_agent_config_weights_sum_to_one():
    import config
    total = sum(config.WEIGHTS.values())
    assert abs(total - 1.0) < 1e-10


def test_data_agent_config_tickers_and_weights_keys_match():
    import config
    assert set(config.TICKERS) == set(config.WEIGHTS.keys())
