# ETF Portfolio Risk Analytics

![Python](https://img.shields.io/badge/Python-3.14-blue?logo=python&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-61%20passed-brightgreen?logo=pytest)
![License](https://img.shields.io/badge/License-MIT-lightgrey)
![Data](https://img.shields.io/badge/Data-yfinance-orange)

A quantitative risk analytics system for a 7-ETF diversified portfolio — covering
volatility, drawdowns, correlation, tail risk, and stress testing across 10+ years of
daily market data (2016–2026).

> **Disclaimer:** This project is historical analysis for educational and portfolio research
> purposes only. Nothing here constitutes investment advice. Past performance does not
> guarantee future results.

---

## Business Problem

Portfolio managers and wealth management analysts need to answer a core question:
**does adding bonds, gold, real estate, and international equities to an equity-heavy
portfolio actually reduce risk — and at what return cost?**

This project quantifies that tradeoff for a $100,000 notional portfolio using 10+ years of
live ETF data. It measures downside protection during named market crises, exposes hidden
risk concentration, and identifies which holdings are genuine diversifiers versus redundant
equity betas in disguise.

---

## Visual Preview

**Cumulative Returns — All ETFs vs Portfolio**
![Cumulative Returns](images/cumulative_returns.png)

**Portfolio vs SPY Benchmark**
![Portfolio vs SPY](images/portfolio_vs_spy.png)

**Risk / Return Scatter — ETFs & Portfolio**
![Risk Return Scatter](images/risk_return_scatter.png)

**Portfolio Drawdown from Peak**
![Drawdown Chart](images/drawdown_chart.png)

**Risk Contribution by ETF**
![Risk Contribution](images/risk_contribution.png)

---

## Portfolio

Seven ETFs spanning U.S. large-cap, growth, small-cap, investment-grade bonds, gold,
real estate, and international developed markets.

| ETF | Name | Weight | Asset Class |
|---|---|---|---|
| SPY | SPDR S&P 500 ETF | 30% | U.S. Large-Cap Equity |
| QQQ | Invesco NASDAQ-100 ETF | 15% | U.S. Growth / Tech Equity |
| IWM | iShares Russell 2000 ETF | 10% | U.S. Small-Cap Equity |
| AGG | iShares Core U.S. Aggregate Bond ETF | 20% | Investment-Grade Bonds |
| GLD | SPDR Gold Shares | 10% | Real Assets / Inflation Hedge |
| VNQ | Vanguard Real Estate ETF | 5% | Real Estate (REIT) |
| EFA | iShares MSCI EAFE ETF | 10% | International Developed Equity |

**Notional value:** $100,000 · **Benchmark:** SPY · **Period:** 2016-01-05 → 2026-05-28

---

## Key Business Questions Answered

| Question | Answer |
|---|---|
| Did diversification reduce drawdown? | Yes — MDD −25.2% vs SPY −33.7% (8.6 pp shallower) |
| What was the return cost? | −2.97 pp CAGR annually (12.49% portfolio vs 15.46% SPY) |
| Are risk-adjusted returns preserved? | Yes — Sharpe 0.638 vs SPY 0.642 (virtually identical) |
| Which asset is the best diversifier? | GLD: 0.066 correlation to SPY, 14.33% CAGR, 2.9% risk contribution |
| Where is risk concentrated? | SPY + QQQ + IWM = 45% of capital but 77.6% of variance |
| How did the portfolio hold up in crises? | Outperformed SPY in all three stress periods tested |
| What is the daily tail loss? | VaR 95%: −1.24% · CVaR 95%: −1.98% (~$1,976 on $100K) |

---

## Key Findings

Portfolio CAGR of **+12.49%** with **13.29% annualized volatility** over 10+ years.

| Metric | Portfolio | SPY |
|---|---|---|
| CAGR | +12.49% | +15.46% |
| Annualized Volatility | 13.29% | 17.85% |
| Sharpe Ratio (rf = 4%) | 0.638 | 0.642 |
| Sortino Ratio | 0.783 | 0.774 |
| Max Drawdown | −25.16% | −33.72% |
| VaR 95% (daily) | 1.24% | — |
| CVaR 95% (daily) | 1.98% | — |

**Stress-period outperformance vs SPY:**

| Crisis | Portfolio | SPY | Gap |
|---|---|---|---|
| COVID Crash (2020-02-19 → 2020-03-23) | −24.89% | −33.40% | +8.51 pp |
| 2022 Bear Market (2022-01-03 → 2022-10-12) | −22.72% | −24.06% | +1.34 pp |
| 2018 Q4 Selloff (2018-10-03 → 2018-12-24) | −13.01% | −19.16% | +6.15 pp |

**Risk concentration:** SPY contributes 39.1% of portfolio variance on a 30% weight
(1.30× ratio). AGG holds 20% of capital but contributes only 2.2% of variance.

See [FINDINGS.md](FINDINGS.md) for the full 7-insight analysis, suggested reallocation,
limitations, and next steps.

---

## Data Source & Reproducibility

| Source | Role |
|---|---|
| **yfinance** | Primary — adjusted close prices via Yahoo Finance |
| **Stooq (pandas-datareader)** | Fallback if yfinance is unavailable |
| **Synthetic GBM** | Offline fallback — seeded (seed=42), clearly flagged in output |

Prices are cached locally as Parquet files in `data/cache/` with a 24-hour TTL. Re-running
any script within the TTL window reads from cache — no network required. All processed
returns are saved to `data/processed/`.

Raw data directories are gitignored. Clone the repo and run `python setup_data.py` to
populate the cache from scratch.

---

## Tech Stack

| Layer | Libraries |
|---|---|
| Data | `yfinance 1.4`, `pandas-datareader`, `pandas`, `pyarrow` |
| Numerics | `numpy`, `scipy` |
| Visualization | `matplotlib`, `seaborn` |
| Notebook | `jupyter`, `ipykernel`, `nbformat` |
| Testing | `pytest`, `pytest-cov` |
| Language | Python 3.14 |

---

## Analytics Workflow

```
yfinance / Stooq / Synthetic GBM
           │
     analytics/pipeline.py          ← load, clean, cache, compute returns
           │
      data_agent.py                 ← orchestrates pipeline, returns data dict
           │
   ┌───────┴──────────┐
   │                  │
analytics/         notebooks/
risk_metrics.py    eda_portfolio.ipynb
   │
analytics/
generate_visuals.py  → images/*.png
```

**`data_agent.run()`** is the single entry point for downstream consumers. It returns a
dictionary with keys: `prices`, `simple_returns`, `log_returns`, `portfolio_returns`,
`cumulative_returns`, `portfolio_cumulative_returns`, `weights`, `source`.

---

## Risk Metrics Layer

`analytics/risk_metrics.py` provides 17 pure functions — no file I/O, stateless,
DataFrames/Series in, values out:

| Function | Description |
|---|---|
| `calculate_simple_returns` | Arithmetic period returns (r = ΔP/P) |
| `calculate_log_returns` | Continuously compounded log returns |
| `portfolio_returns` | Daily weighted portfolio return |
| `cumulative_returns` | Compounded wealth curve (C_t = ∏(1 + r_i) − 1) |
| `annualized_return` | CAGR via geometric compounding |
| `annualized_volatility` | σ_daily × √252 |
| `sharpe_ratio` | (CAGR − rf) / annualized vol |
| `sortino_ratio` | (CAGR − rf) / downside deviation |
| `drawdown_series` | Rolling peak-to-trough loss series |
| `max_drawdown` | Worst peak-to-trough loss |
| `calmar_ratio` | CAGR / \|max drawdown\| |
| `historical_var` | Empirical quantile VaR (positive loss) |
| `conditional_var` | Expected Shortfall — mean loss beyond VaR |
| `correlation_matrix` | Pairwise Pearson correlation |
| `rolling_volatility` | Trailing window annualized vol |
| `risk_contribution` | Component variance decomposition (RC_i = w_i × (Σw)_i) |
| `stress_period_performance` | Total return / MDD / vol for named crisis windows |

All metrics are annualized to 252 trading days. VaR and CVaR are returned as positive
loss magnitudes. Functions accept both `pd.Series` (single asset) and `pd.DataFrame`
(multi-asset) and dispatch accordingly.

---

## EDA Notebook

`notebooks/eda_portfolio.ipynb` — 34 cells, fully executed, covering:

1. Portfolio construction and allocation
2. Price and returns overview
3. Cumulative wealth curves
4. Risk/return scatter with Sharpe reference line
5. Pairwise correlation heatmap
6. 63-day rolling volatility with stress-period shading
7. Drawdown analysis with MDD annotation
8. Tail risk — return distribution, VaR and CVaR overlaid
9. Risk contribution decomposition
10. Stress period performance (COVID, 2022, 2018 Q4)
11. Portfolio interpretation and suggested reallocation

All charts are inline. No external dependencies beyond the project venv.

---

## Testing

`tests/test_finance.py` — **61 tests, all offline** (no network calls, no file I/O).

```
$ python -m pytest tests/ -v
61 passed in 0.43s
```

Coverage includes:

| Area | Tests |
|---|---|
| Simple and log returns (shape, values, edge cases) | 9 |
| Portfolio return computation and normalization | 3 |
| Cumulative return compounding | 4 |
| Annualized return and volatility | 6 |
| Sharpe and Sortino ratios (incl. zero-vol and no-downside edge cases) | 6 |
| Drawdown series and max drawdown | 5 |
| Calmar ratio | 2 |
| VaR and CVaR | 5 |
| Correlation matrix | 4 |
| Rolling volatility | 2 |
| Risk contribution (variance sum, sign, normalization) | 3 |
| Stress period performance | 4 |
| Pipeline (NaN handling, forward-fill) | 2 |
| DataAgent integration (keys, shapes, config) | 6 |

DataAgent tests use `monkeypatch` to stub `load_prices` and `save_processed`,
keeping the full suite network-free.

---

## How to Run

**1. Clone and install**

```bash
git clone https://github.com/gzurlo/etf-portfolio-risk-analytics.git
cd etf-portfolio-risk-analytics
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

**2. Download and cache data**

```bash
python setup_data.py              # cache from yfinance (or fallback)
python setup_data.py --refresh    # force re-download
```

**3. Run the data agent smoke test**

```bash
python data_agent.py
```

**4. Generate all static charts**

```bash
python analytics/generate_visuals.py
# → saves 10 PNGs to images/
```

**5. Run the full risk metrics smoke test**

```bash
python -m analytics.risk_metrics
```

**6. Open the EDA notebook**

```bash
jupyter notebook notebooks/eda_portfolio.ipynb
```

**7. Run the test suite**

```bash
python -m pytest tests/ -v
```

---

## Project Structure

```
etf-portfolio-risk-analytics/
├── config.py                     # all constants: tickers, weights, dates, paths
├── data_agent.py                 # pipeline orchestrator — call data_agent.run()
├── setup_data.py                 # CLI: download and cache price data
│
├── analytics/
│   ├── pipeline.py               # load, cache, clean, compute returns
│   ├── risk_metrics.py           # 17 pure risk/return metric functions
│   └── generate_visuals.py       # generate 10 static PNG charts
│
├── notebooks/
│   └── eda_portfolio.ipynb       # 34-cell executed EDA notebook
│
├── tests/
│   └── test_finance.py           # 61 offline unit + integration tests
│
├── images/                       # generated PNG outputs (committed)
│   ├── cumulative_returns.png
│   ├── portfolio_vs_spy.png
│   ├── risk_return_scatter.png
│   ├── correlation_heatmap.png
│   ├── rolling_volatility.png
│   ├── drawdown_chart.png
│   ├── return_distribution_var.png
│   ├── risk_contribution.png
│   ├── stress_period_returns.png
│   └── allocation_pie.png
│
├── data/
│   ├── cache/                    # parquet price cache (gitignored)
│   └── processed/                # computed returns (gitignored)
│
├── FINDINGS.md                   # 7-insight business analysis + recommendations
├── requirements.txt
└── LICENSE
```

---

## Limitations

- **Historical analysis only.** All results are computed from the 2016–2026 sample period.
  This period captured an equity bull market, a pandemic shock, and a rate-hiking cycle —
  it is not representative of all economic regimes.
- **No transaction costs or taxes.** Daily rebalancing to fixed weights is assumed with
  zero friction.
- **Fixed risk-free rate.** A constant 4% is used throughout; the actual Fed Funds rate
  varied from near zero to over 5% during this period.
- **Correlation instability.** Full-period average correlations understate how sharply
  diversification benefits collapse during equity-specific crises.
- **Static weights.** No dynamic rebalancing or volatility-targeting overlay is modeled.
- **Synthetic fallback data** (if used) is clearly flagged in pipeline output and is not
  used for the numbers in this README or FINDINGS.md, which are sourced from live data.

---

*ETF Portfolio Risk Analytics — Gianluca Zurlo · 2026 · MIT License*
