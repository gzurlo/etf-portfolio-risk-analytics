# Portfolio Risk Analysis — Key Findings

**ETF Portfolio Risk Analytics**
Analysis period: 2016-01-05 → 2026-05-28 (2,614 trading days, ~10.4 years)
Portfolio: 7-ETF diversified portfolio, $100,000 notional
Benchmark: SPY (SPDR S&P 500 ETF)

> **Disclaimer:** This report is based on historical market data and is intended for
> educational and analytical purposes only. Past performance does not guarantee future
> results. Nothing in this document constitutes investment advice.

---

## Executive Summary

The 7-ETF diversified portfolio delivered a **12.49% annualized return (CAGR)** over the
analysis period, compared to **15.46% for SPY** — a 2.97 percentage point annual gap. In
exchange for that return shortfall, the portfolio reduced maximum drawdown by **8.6
percentage points** (−25.2% vs −33.7% for SPY) and annual volatility by **4.6 percentage
points** (13.3% vs 17.9%). On a risk-adjusted basis, the two are nearly identical: Sharpe
ratio of 0.638 for the portfolio versus 0.642 for SPY.

The core finding is that diversification across bonds, gold, real estate, and international
equities bought meaningful downside protection without materially degrading risk-adjusted
returns. However, the current allocation has structural inefficiencies: **three equity ETFs
account for 62% of portfolio variance** despite holding only 45% of capital, and two
holdings (VNQ and IWM) show the weakest risk-adjusted profiles while providing limited
diversification benefit relative to SPY.

---

## Findings

### 1. Diversification Reduced Drawdown Without Sacrificing Risk-Adjusted Returns

**Finding:** The portfolio achieved near-SPY risk-adjusted returns (Sharpe 0.638 vs 0.642)
while reducing maximum drawdown by 8.6 percentage points and annual volatility by 4.6
percentage points.

**Evidence:**

| Metric | Portfolio | SPY |
|---|---|---|
| CAGR | +12.49% | +15.46% |
| Annualized Volatility | 13.29% | 17.85% |
| Sharpe Ratio (rf = 4%) | 0.638 | 0.642 |
| Sortino Ratio | 0.783 | 0.774 |
| Max Drawdown | −25.16% | −33.72% |
| Total Return (10.4 yr) | +238.9% | +344.1% |

**Interpretation:** The portfolio sacrificed ~3 percentage points of annual return to absorb
a shock that was 8.6 points shallower at its worst. The Sortino ratio (which penalizes only
downside volatility) is slightly *higher* than SPY's, indicating that the return distribution
skews more favorably once upside volatility is removed from the denominator.

**Recommendation:** For clients who experience loss aversion — or portfolios with scheduled
drawdowns such as endowments or retirees in distribution phase — the −8.6 pp drawdown
reduction is a meaningful risk-management outcome. The cost is an estimated ~$105K in
forgone terminal wealth on a $100K initial investment over 10 years. This is a concrete,
quantifiable tradeoff to present to stakeholders.

---

### 2. Three Equity Positions Concentrate 62% of Portfolio Risk

**Finding:** SPY, QQQ, and IWM collectively represent 45% of capital but drive 77.6% of
portfolio variance. SPY alone contributes 39.1% of variance on a 30% weight.

**Evidence:**

| ETF | Weight | Risk Contribution | Risk / Weight Ratio |
|---|---|---|---|
| SPY | 30% | 39.1% | 1.30× |
| QQQ | 15% | 23.1% | 1.54× |
| IWM | 10% | 15.4% | 1.54× |
| EFA | 10% | 11.5% | 1.15× |
| VNQ | 5% | 5.9% | 1.18× |
| GLD | 10% | 2.9% | 0.29× |
| AGG | 20% | 2.2% | 0.11× |

**Interpretation:** The capital allocation does not match the risk allocation. A portfolio
analyst who believes they are "20% in bonds" is effectively running a portfolio where bonds
contribute only 2.2% of variance. The three U.S. equity ETFs are highly correlated
(SPY-QQQ: 0.934, SPY-IWM: 0.866, QQQ-IWM: 0.766), so increasing allocation between them
provides near-zero incremental diversification.

**Recommendation:** Risk-budget the portfolio rather than capital-budget it. If the target
is no single asset class exceeding 40% of variance, SPY is already at 39.1% and will breach
that threshold in any equity bull market. Consider either trimming SPY/QQQ/IWM or increasing
genuine diversifiers (GLD, AGG) to rebalance the risk budget.

---

### 3. Gold (GLD) Is the Most Efficient Diversifier in the Portfolio

**Finding:** GLD combines the lowest equity correlation of any holding (0.066 with SPY)
with a competitive 14.33% CAGR — yielding a risk contribution of only 2.9% on a 10% weight.

**Evidence:**

| ETF | Correlation with SPY | CAGR | Sharpe | Risk Contribution |
|---|---|---|---|---|
| GLD | 0.066 | +14.33% | 0.644 | 2.9% |
| AGG | 0.123 | +1.95% | −0.385 | 2.2% |
| EFA | 0.845 | +8.99% | 0.288 | 11.5% |

During the 2018 Q4 Selloff, GLD returned **+5.40%** while SPY fell −19.16%. During the
COVID Crash, GLD fell only −3.05% versus SPY's −33.40%.

**Interpretation:** GLD functions as a genuine crisis hedge while also delivering positive
long-run real returns — a combination that AGG (the traditional defensive) has failed to
provide over this period. GLD's 0.066 correlation to SPY means it moves almost independently
from equities, maximizing portfolio-level Sharpe through variance reduction.

**Recommendation:** The current 10% GLD allocation is undersized relative to its
diversification efficiency. Increasing GLD toward 15–18% would reduce portfolio variance
with minimal CAGR drag. This is especially relevant in inflationary or dollar-weakening
environments where gold historically outperforms nominal bonds.

---

### 4. AGG Has Underperformed Its Risk-Free Alternative Over the Full Period

**Finding:** AGG delivered a 1.95% CAGR over 10+ years — below the 4% risk-free rate
proxy used in this analysis — resulting in a negative Sharpe ratio of −0.385.

**Evidence:**

- AGG CAGR: +1.95%
- AGG Sharpe: −0.385 (risk-free rate: 4.0%)
- AGG Sortino: −0.480
- AGG Max Drawdown: −18.43% (the largest drawdown came in 2022, a rate-hiking cycle)
- AGG correlation to SPY: 0.123

**Interpretation:** The 2022 rate hike cycle — the most aggressive Fed tightening in four
decades — drove simultaneous equity and bond losses, eliminating the traditional
stock-bond diversification benefit. AGG's −14.96% return during the 2022 Bear Market
alongside SPY's −24.06% meant both major asset classes fell together.

Despite this, AGG's 0.123 correlation to SPY and its role during equity-specific crises
(COVID: −1.37%; 2018 Q4: +1.41%) means it retains flight-to-quality value in recessions
driven by demand shocks rather than interest rate shocks.

**Recommendation:** A 20% allocation to AGG warrants scrutiny in a higher-for-longer rate
environment. Consider trimming to 15–18% and reallocating the freed capital toward GLD or
shorter-duration fixed income. Do not eliminate AGG entirely: its near-zero equity
correlation provides portfolio-level variance reduction that does not appear in its
standalone CAGR.

---

### 5. VNQ and IWM Show the Weakest Risk-Adjusted Profiles With Limited Diversification Benefit

**Finding:** VNQ (Sharpe 0.101, MDD −42.40%) and IWM (Sharpe 0.317, MDD −41.13%) are the
two lowest risk-adjusted performers, while maintaining high correlations to SPY
(VNQ: 0.724, IWM: 0.866). They add equity beta without adding meaningful diversification.

**Evidence:**

| ETF | CAGR | Sharpe | MDD | Corr. with SPY | Risk Contribution |
|---|---|---|---|---|---|
| IWM | +11.27% | 0.317 | −41.13% | 0.866 | 15.4% |
| VNQ | +6.07% | 0.101 | −42.40% | 0.724 | 5.9% |
| SPY | +15.46% | 0.642 | −33.72% | 1.000 | 39.1% |

During the COVID Crash: IWM fell −40.37%, VNQ fell −42.33% — the two worst-performing
positions in the portfolio, both worse than SPY's −33.40%.

**Interpretation:** IWM and VNQ are essentially leveraged proxies for SPY in a risk-off
environment: they fall harder without a compensating return premium over the full period.
VNQ's Sortino of 0.123 — the lowest in the portfolio — confirms that most of its volatility
is downside volatility.

**Recommendation:** Reduce IWM from 10% to 5% and consider reducing VNQ from 5% to 3%.
The freed capital should flow into assets with lower equity correlation. This change would
reduce the equity cluster's dominance in the risk budget without eliminating small-cap or
real estate exposure entirely.

---

### 6. The Portfolio Consistently Outperformed SPY in Every Stress Scenario

**Finding:** In all three tested market stress events, the diversified portfolio
outperformed SPY on total return, with the largest protection gap during the 2018 Q4
Selloff (6.15 percentage points shallower).

**Evidence:**

| Stress Period | Dates | Duration | Portfolio | SPY | Outperformance |
|---|---|---|---|---|---|
| COVID Crash | 2020-02-19 → 2020-03-23 | 24 days | −24.89% | −33.40% | +8.51 pp |
| 2022 Bear Market | 2022-01-03 → 2022-10-12 | 196 days | −22.72% | −24.06% | +1.34 pp |
| 2018 Q4 Selloff | 2018-10-03 → 2018-12-24 | 57 days | −13.01% | −19.16% | +6.15 pp |

During the 2018 Q4 Selloff — a rate-concern-driven equity decline — AGG returned +1.41%
and GLD returned +5.40%, providing genuine ballast. During COVID (a demand shock), AGG held
at −1.37% and GLD at −3.05% while all equity positions fell sharply.

**Interpretation:** Diversification delivered on its stress-testing thesis in every
scenario. The 2022 Bear Market showed the smallest outperformance (1.34 pp) because it was
rate-driven and hurt both bonds and equities — the scenario where a traditional 60/40
allocation performs worst.

**Recommendation:** Stress-period analysis provides credible evidence for client-facing
performance attribution. Presenting portfolio vs benchmark drawdowns side-by-side during
named crises is more actionable than quoting annualized Sharpe ratios to most stakeholders.

---

### 7. Tail Risk Is Moderate but Meaningful at Scale

**Finding:** The portfolio's daily 95% VaR is −1.24% and CVaR (Expected Shortfall) is
−1.98%, implying that on the worst 5% of trading days, the portfolio loses an average of
nearly 2%.

**Evidence:**

- 95% VaR (daily): −1.24% → −$1,242 on $100K
- 95% CVaR (daily): −1.98% → −$1,976 on $100K
- Rolling 63-day vol range: 3.78% → 43.64% annualized
- Rolling vol mean: 11.67% (well below the annualized 13.29%, indicating right-skewed vol spikes)
- Days in drawdown >5%: 629 (24.1% of all trading days)
- MDD reached on: 2020-03-23 at −25.16%

**Interpretation:** The gap between VaR (1.24%) and CVaR (1.98%) — a ratio of 1.59× —
indicates a moderately fat-tailed return distribution. On the worst 5% of days, losses are
59% larger than the VaR threshold. Annualized, the portfolio spent roughly one quarter of
all trading days more than 5% below its prior peak.

**Recommendation:** VaR alone is insufficient for tail risk communication. CVaR provides
a more honest picture of expected loss conditional on a bad day occurring. For a $1M
portfolio, the CVaR-implied expected loss on a 5th-percentile day is ~$19,760. This number
is material and should be disclosed in risk reporting alongside Sharpe and MDD figures.

---

## Suggested Allocation Adjustment

Based on the findings above — specifically risk concentration in equity ETFs, GLD's
underutilized diversification efficiency, and VNQ/IWM's weak risk-adjusted profiles — the
following reallocation is worth evaluating:

| ETF | Current | Proposed | Change | Rationale |
|---|---|---|---|---|
| SPY | 30% | 27% | −3% | Reduce dominant risk contributor slightly |
| QQQ | 15% | 12% | −3% | Trim tech concentration; 1.54× risk/weight ratio |
| IWM | 10% | 5% | −5% | Weakest large-allocation Sharpe; high SPY correlation |
| AGG | 20% | 18% | −2% | Below risk-free CAGR; trim but retain flight-to-quality role |
| GLD | 10% | 18% | +8% | Highest diversification efficiency; genuine crisis hedge |
| VNQ | 5% | 5% | 0% | Maintain small real estate exposure |
| EFA | 10% | 15% | +5% | Geographic diversification; moderate correlation offset |

**Expected directional effects (not backtested):**
- Reduced equity variance cluster dominance (estimated equity RC from ~78% toward ~65%)
- Increased defensive allocation via GLD (low-correlation, positive real return)
- Marginally improved Sharpe through variance reduction, at some CAGR cost

> **Note:** This reallocation is directional and illustrative. It has not been
> backtested over the analysis period or stress-tested against future rate or inflation
> scenarios. Transaction costs, tax implications, and individual mandate constraints are
> not modeled.

---

## Limitations

1. **Look-back period bias.** The 2016–2026 period captured an extended equity bull
   market, a pandemic demand shock, a rate-hiking cycle, and a tech boom. The results are
   not representative of all economic regimes.

2. **Survivorship and index composition.** ETF index constituents change over time. SPY,
   QQQ, and IWM track indices that are rebalanced; this analysis treats each as a static
   ticker.

3. **No transaction costs or taxes.** The analysis assumes daily rebalancing to fixed
   weights with zero friction. In practice, rebalancing introduces costs and potential
   taxable events.

4. **Risk-free rate is fixed.** A constant 4% risk-free rate is used throughout.
   The actual Fed Funds rate ranged from near zero (2016–2022) to over 5% (2023–2024).
   Sharpe ratios computed against a time-varying risk-free rate would differ.

5. **Stress periods are predefined.** The three stress windows were selected based on
   known historical events. A forward-looking model would not know where to draw these
   windows in advance.

6. **Synthetic fallback data.** If live data was unavailable during pipeline execution,
   returns were simulated using Geometric Brownian Motion with fixed parameters. All
   results in this document are based on the `cache` source (live yfinance data).

7. **Correlation instability.** All correlations are full-period averages. During the
   COVID Crash, equity-to-equity correlations spiked toward 1.0 while equity-to-gold
   and equity-to-bond correlations shifted. Crisis-period diversification benefits may
   be overstated by full-period correlation figures.

---

## Next Steps

1. **Risk-budget reallocation backtest.** Backtest the proposed allocation (SPY 27%,
   QQQ 12%, IWM 5%, AGG 18%, GLD 18%, VNQ 5%, EFA 15%) over the same 10-year period and
   compare Sharpe, MDD, and stress-period outcomes against the current weights.

2. **Rolling correlation analysis.** Compute 63-day rolling pairwise correlations for
   SPY/AGG and SPY/GLD to quantify how diversification benefit shifts across market
   regimes (low-vol expansion vs crisis).

3. **Monte Carlo scenario analysis.** Simulate 1,000+ 10-year paths under different
   interest rate and equity volatility regimes to stress-test the proposed allocation
   against scenarios not captured in the historical sample.

4. **Factor attribution.** Decompose portfolio returns into Fama-French factors
   (market, size, value, momentum) to determine how much of the return is factor-driven
   vs security-selection.

5. **Dynamic rebalancing.** Test whether a volatility-targeting rebalancing rule
   (e.g., reduce equity allocation when 21-day realized vol exceeds a threshold) would
   reduce MDD without materially lowering CAGR.

---

*Generated from: `analytics/risk_metrics.py`, `data_agent.py`, `analytics/generate_visuals.py`*
*Data source: yfinance (cached), 2016-01-05 → 2026-05-28*
