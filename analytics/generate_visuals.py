"""
Generate static PNG portfolio charts and save them to images/.

Usage:
    python analytics/generate_visuals.py
"""
from __future__ import annotations

import sys
from pathlib import Path

_here = Path(__file__).parent
_root = _here.parent
sys.path.insert(0, str(_root))

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import seaborn as sns

import config
from analytics.risk_metrics import (
    annualized_return,
    annualized_volatility,
    conditional_var,
    correlation_matrix,
    drawdown_series,
    historical_var,
    risk_contribution,
    rolling_volatility,
    stress_period_performance,
)

# ── Style ──────────────────────────────────────────────────────────────────────

plt.rcParams.update({
    "figure.facecolor":  "white",
    "axes.facecolor":    "#f8f9fa",
    "axes.grid":         True,
    "grid.color":        "#e9ecef",
    "grid.linewidth":    0.7,
    "axes.spines.top":   False,
    "axes.spines.right": False,
    "font.family":       "sans-serif",
    "font.size":         11,
    "axes.titlesize":    13,
    "axes.titleweight":  "bold",
    "axes.labelsize":    11,
    "legend.fontsize":   9,
    "legend.framealpha": 0.9,
})

ETF_COLOR = {
    "SPY":       "#1f77b4",
    "QQQ":       "#ff7f0e",
    "IWM":       "#2ca02c",
    "AGG":       "#d62728",
    "GLD":       "#9467bd",
    "VNQ":       "#8c564b",
    "EFA":       "#e377c2",
    "Portfolio": "#17becf",
}

STRESS_FILL = {
    "COVID Crash":      "#fee2e2",
    "2022 Bear Market": "#fef3c7",
    "2018 Q4 Selloff":  "#e0e7ff",
}


# ── Helpers ────────────────────────────────────────────────────────────────────

def _save(fig: plt.Figure, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  saved → {path}")
    return path


def _add_stress_spans(ax: plt.Axes) -> None:
    for name, (start, end) in config.STRESS_PERIODS.items():
        ax.axvspan(
            pd.Timestamp(start), pd.Timestamp(end),
            alpha=0.25, color=STRESS_FILL.get(name, "#f3f4f6"),
        )


# ── Charts ─────────────────────────────────────────────────────────────────────

def plot_cumulative_returns(data: dict, images_dir: Path) -> Path:
    cum_ret  = data["cumulative_returns"]
    port_cum = data["portfolio_cumulative_returns"]

    fig, ax = plt.subplots(figsize=(12, 6))
    for tkr in config.TICKERS:
        ax.plot(cum_ret.index, cum_ret[tkr] * 100,
                color=ETF_COLOR[tkr], linewidth=1.2, alpha=0.75, label=tkr)
    ax.plot(port_cum.index, port_cum * 100,
            color=ETF_COLOR["Portfolio"], linewidth=2.5, label="Portfolio", zorder=5)
    ax.axhline(0, color="#6b7280", linewidth=0.8, linestyle="--")
    ax.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax.set_title("Cumulative Returns — All ETFs vs Portfolio")
    ax.set_xlabel("Date")
    ax.set_ylabel("Cumulative Return (%)")
    ax.legend(loc="upper left", ncol=2)
    fig.tight_layout()
    return _save(fig, images_dir / "cumulative_returns.png")


def plot_portfolio_vs_spy(data: dict, images_dir: Path) -> Path:
    port_cum = data["portfolio_cumulative_returns"] * 100
    spy_cum  = data["cumulative_returns"]["SPY"] * 100
    idx      = port_cum.index
    pv       = port_cum.values
    sv       = spy_cum.values

    fig, ax = plt.subplots(figsize=(12, 6))
    ax.plot(idx, pv, color=ETF_COLOR["Portfolio"], linewidth=2, label="Portfolio")
    ax.plot(idx, sv, color=ETF_COLOR["SPY"],       linewidth=2, label="SPY (Benchmark)")
    ax.fill_between(idx, pv, sv, where=(pv >= sv),
                    alpha=0.20, color="#22c55e", label="Outperforming")
    ax.fill_between(idx, pv, sv, where=(pv < sv),
                    alpha=0.20, color="#ef4444", label="Underperforming")
    ax.axhline(0, color="#6b7280", linewidth=0.8, linestyle="--")
    ax.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax.set_title("Portfolio vs SPY Benchmark — Cumulative Return")
    ax.set_xlabel("Date")
    ax.set_ylabel("Cumulative Return (%)")
    ax.legend(loc="upper left")
    fig.tight_layout()
    return _save(fig, images_dir / "portfolio_vs_spy.png")


def plot_risk_return_scatter(data: dict, images_dir: Path) -> Path:
    simple_ret = data["simple_returns"]
    port_ret   = data["portfolio_returns"]
    all_rets   = {**{t: simple_ret[t] for t in config.TICKERS}, "Portfolio": port_ret}

    vols = {t: annualized_volatility(r) * 100 for t, r in all_rets.items()}
    rets = {t: annualized_return(r) * 100 for t, r in all_rets.items()}
    rfr_pct   = config.RISK_FREE_RATE * 100
    vol_max   = max(vols.values())
    vol_range = np.linspace(0, vol_max * 1.2, 200)

    fig, ax = plt.subplots(figsize=(9, 7))
    ax.plot(vol_range, rfr_pct + vol_range,
            linestyle="--", color="#9ca3af", linewidth=1.2, label="Sharpe = 1.0")
    ax.axhline(rfr_pct, color="#6b7280", linewidth=0.8, linestyle=":",
               label=f"Risk-free rate ({rfr_pct:.0f}%)")

    for tkr in list(config.TICKERS) + ["Portfolio"]:
        ax.scatter(vols[tkr], rets[tkr],
                   color=ETF_COLOR[tkr], s=130, zorder=5,
                   edgecolors="white", linewidth=1.5)
        ax.annotate(
            tkr, (vols[tkr], rets[tkr]),
            textcoords="offset points", xytext=(7, 3),
            fontsize=9, fontweight="bold" if tkr == "Portfolio" else "normal",
        )

    ax.xaxis.set_major_formatter(mtick.PercentFormatter())
    ax.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax.set_xlabel("Annualized Volatility (%)")
    ax.set_ylabel("Annualized Return / CAGR (%)")
    ax.set_title("Risk / Return — ETFs & Portfolio")
    ax.legend(fontsize=9)
    fig.tight_layout()
    return _save(fig, images_dir / "risk_return_scatter.png")


def plot_correlation_heatmap(data: dict, images_dir: Path) -> Path:
    corr = correlation_matrix(data["simple_returns"])

    fig, ax = plt.subplots(figsize=(8, 7))
    sns.heatmap(
        corr, ax=ax,
        annot=True, fmt=".2f",
        cmap="RdYlGn", vmin=-1, vmax=1,
        linewidths=0.5, linecolor="white",
        annot_kws={"size": 10},
        cbar_kws={"shrink": 0.8},
    )
    ax.set_title("Pairwise Return Correlation Matrix")
    ax.set_xticklabels(ax.get_xticklabels(), rotation=0)
    ax.set_yticklabels(ax.get_yticklabels(), rotation=0)
    fig.tight_layout()
    return _save(fig, images_dir / "correlation_heatmap.png")


def plot_rolling_volatility(data: dict, images_dir: Path) -> Path:
    simple_ret = data["simple_returns"]
    port_ret   = data["portfolio_returns"]
    roll_etfs  = rolling_volatility(simple_ret, window=63) * 100
    roll_port  = rolling_volatility(port_ret, window=63) * 100

    fig, ax = plt.subplots(figsize=(12, 6))
    _add_stress_spans(ax)
    for tkr in config.TICKERS:
        ax.plot(roll_etfs.index, roll_etfs[tkr],
                color=ETF_COLOR[tkr], linewidth=1.0, alpha=0.65, label=tkr)
    ax.plot(roll_port.index, roll_port,
            color=ETF_COLOR["Portfolio"], linewidth=2.5, label="Portfolio", zorder=5)

    etf_handles, etf_labels = ax.get_legend_handles_labels()
    stress_patches = [
        mpatches.Patch(color=STRESS_FILL[n], alpha=0.6, label=n)
        for n in config.STRESS_PERIODS
    ]
    ax.legend(
        handles=etf_handles + stress_patches,
        labels=etf_labels + list(config.STRESS_PERIODS),
        loc="upper left", ncol=3, fontsize=8,
    )
    ax.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax.set_title("63-Day Rolling Annualized Volatility")
    ax.set_xlabel("Date")
    ax.set_ylabel("Annualized Volatility (%)")
    fig.tight_layout()
    return _save(fig, images_dir / "rolling_volatility.png")


def plot_drawdown_chart(data: dict, images_dir: Path) -> Path:
    port_ret = data["portfolio_returns"]
    dd       = drawdown_series(port_ret) * 100
    mdd_val  = float(dd.min())
    mdd_date = dd.idxmin()

    fig, ax = plt.subplots(figsize=(12, 5))
    _add_stress_spans(ax)
    ax.fill_between(dd.index, dd.values, 0,
                    alpha=0.70, color="#ef4444", label="Drawdown")
    ax.plot(dd.index, dd.values, color="#dc2626", linewidth=1.0)
    ax.scatter([mdd_date], [mdd_val], color="#7f1d1d", s=80, zorder=6)
    ax.annotate(
        f"MDD: {mdd_val:.1f}%\n{mdd_date.date()}",
        xy=(mdd_date, mdd_val), xytext=(20, -25),
        textcoords="offset points", fontsize=9, fontweight="bold",
        arrowprops=dict(arrowstyle="->", color="#374151"),
        color="#7f1d1d",
    )
    ax.axhline(0, color="#6b7280", linewidth=0.8)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax.set_title("Portfolio Drawdown from Peak")
    ax.set_xlabel("Date")
    ax.set_ylabel("Drawdown (%)")
    ax.set_ylim(top=5)

    dd_patch = mpatches.Patch(color="#ef4444", alpha=0.7, label="Drawdown")
    stress_patches = [
        mpatches.Patch(color=STRESS_FILL[n], alpha=0.6, label=n)
        for n in config.STRESS_PERIODS
    ]
    ax.legend(handles=[dd_patch] + stress_patches, loc="lower left", fontsize=8)
    fig.tight_layout()
    return _save(fig, images_dir / "drawdown_chart.png")


def plot_return_distribution_var(data: dict, images_dir: Path) -> Path:
    port_ret = data["portfolio_returns"]
    var95    = historical_var(port_ret, confidence=0.95)
    cvar95   = conditional_var(port_ret, confidence=0.95)
    ret_pct  = port_ret * 100

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(ret_pct, bins=80, color=ETF_COLOR["Portfolio"], alpha=0.7,
            edgecolor="white", linewidth=0.3, label="Daily returns")
    ax.axvline(-var95 * 100, color="#f59e0b", linewidth=2, linestyle="--",
               label=f"VaR 95%:  −{var95*100:.2f}%")
    ax.axvline(-cvar95 * 100, color="#dc2626", linewidth=2, linestyle="--",
               label=f"CVaR 95%: −{cvar95*100:.2f}%")
    ax.axvline(0, color="#6b7280", linewidth=0.8, linestyle=":")
    ax.xaxis.set_major_formatter(mtick.PercentFormatter())
    ax.set_xlabel("Daily Return (%)")
    ax.set_ylabel("Frequency")
    ax.set_title("Portfolio Daily Return Distribution — VaR & CVaR (95%)")
    ax.legend()
    fig.tight_layout()
    return _save(fig, images_dir / "return_distribution_var.png")


def plot_risk_contribution(data: dict, images_dir: Path) -> Path:
    simple_ret = data["simple_returns"]
    weights    = data["weights"]

    rc       = risk_contribution(simple_ret, weights)
    port_var = rc.sum()
    pct_rc   = (rc / port_var * 100).sort_values(ascending=True)

    tickers_asc = pct_rc.index.tolist()
    vals_asc    = pct_rc.values
    colors_asc  = [ETF_COLOR[t] for t in tickers_asc]

    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.barh(tickers_asc, vals_asc, color=colors_asc,
                   edgecolor="white", height=0.6)
    for bar, v in zip(bars, vals_asc):
        ax.text(v + 0.6, bar.get_y() + bar.get_height() / 2,
                f"{v:.1f}%", va="center", fontsize=10, fontweight="bold")

    for t in tickers_asc:
        w_pct = weights[t] * 100
        y_pos = tickers_asc.index(t)
        ax.scatter(w_pct, y_pos, marker="|", s=200, color="#374151",
                   zorder=5, linewidth=2)

    w_marker = mpatches.Patch(facecolor="#374151", label="Portfolio weight")
    ax.legend(handles=[w_marker], fontsize=9, framealpha=0.9, loc="lower right")
    ax.set_xlabel("% of Portfolio Variance")
    ax.set_title("Risk Contribution by ETF\n(vertical bar = portfolio weight)")
    ax.set_xlim(0, pct_rc.max() * 1.25)
    ax.xaxis.set_major_formatter(mtick.PercentFormatter())
    fig.tight_layout()
    return _save(fig, images_dir / "risk_contribution.png")


def plot_stress_period_returns(data: dict, images_dir: Path) -> Path:
    simple_ret  = data["simple_returns"]
    port_ret    = data["portfolio_returns"]
    etf_stress  = stress_period_performance(simple_ret)
    port_stress = stress_period_performance(port_ret)

    periods      = list(config.STRESS_PERIODS.keys())
    tickers_plot = config.TICKERS + ["Portfolio"]

    rows = []
    for period in periods:
        row: dict = {"period": period}
        for t in config.TICKERS:
            col = f"{t}_return"
            row[t] = etf_stress.loc[period, col] * 100 if col in etf_stress.columns else np.nan
        row["Portfolio"] = port_stress.loc[period, "total_return"] * 100
        rows.append(row)
    df_plot = pd.DataFrame(rows).set_index("period")

    n_tickers = len(tickers_plot)
    x         = np.arange(len(periods))
    width     = 0.70 / n_tickers
    offsets   = (np.arange(n_tickers) - n_tickers / 2 + 0.5) * width

    fig, ax = plt.subplots(figsize=(12, 6))
    for i, tkr in enumerate(tickers_plot):
        ax.bar(x + offsets[i], df_plot[tkr], width,
               color=ETF_COLOR[tkr], edgecolor="white", linewidth=0.5,
               label=tkr, alpha=0.9)

    ax.axhline(0, color="#374151", linewidth=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(periods, fontsize=10)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax.set_ylabel("Total Return (%)")
    ax.set_title("Stress Period Returns by ETF and Portfolio")
    ax.legend(ncol=4, fontsize=8, loc="lower right")
    fig.tight_layout()
    return _save(fig, images_dir / "stress_period_returns.png")


def plot_allocation_pie(data: dict, images_dir: Path) -> Path:
    weights = data["weights"]
    labels  = list(weights.keys())
    sizes   = list(weights.values())
    colors  = [ETF_COLOR[t] for t in labels]

    fig, ax = plt.subplots(figsize=(9, 8))
    wedges, _, autotexts = ax.pie(
        sizes, labels=None, colors=colors,
        autopct="%1.0f%%", startangle=90, pctdistance=0.78,
        wedgeprops=dict(edgecolor="white", linewidth=2),
    )
    for atext in autotexts:
        atext.set_fontsize(10)
        atext.set_fontweight("bold")
        atext.set_color("white")

    ax.legend(
        wedges,
        [f"{t} — {config.ETF_NAMES[t]}" for t in labels],
        title="ETF",
        loc="center left",
        bbox_to_anchor=(1.0, 0, 0.5, 1),
        fontsize=9,
    )
    ax.set_title("Portfolio Allocation", fontsize=14, fontweight="bold", pad=15)
    fig.tight_layout()
    return _save(fig, images_dir / "allocation_pie.png")


# ── Public API ─────────────────────────────────────────────────────────────────

EXPECTED_FILES = [
    "cumulative_returns.png",
    "portfolio_vs_spy.png",
    "risk_return_scatter.png",
    "correlation_heatmap.png",
    "rolling_volatility.png",
    "drawdown_chart.png",
    "return_distribution_var.png",
    "risk_contribution.png",
    "stress_period_returns.png",
    "allocation_pie.png",
]

PLOTTERS = [
    plot_cumulative_returns,
    plot_portfolio_vs_spy,
    plot_risk_return_scatter,
    plot_correlation_heatmap,
    plot_rolling_volatility,
    plot_drawdown_chart,
    plot_return_distribution_var,
    plot_risk_contribution,
    plot_stress_period_returns,
    plot_allocation_pie,
]


def generate_all(data: dict, images_dir: Path | None = None) -> list[Path]:
    if images_dir is None:
        images_dir = config.IMAGES_DIR
    images_dir.mkdir(parents=True, exist_ok=True)
    return [fn(data, images_dir) for fn in PLOTTERS]


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import data_agent

    print("Loading data via DataAgent...")
    data = data_agent.run()
    prices = data["prices"]
    print(
        f"  source : {data['source']}\n"
        f"  rows   : {len(prices):,}\n"
        f"  range  : {prices.index[0].date()} → {prices.index[-1].date()}"
    )

    images_dir = config.IMAGES_DIR
    print(f"\nGenerating {len(EXPECTED_FILES)} charts → {images_dir}\n")
    generate_all(data, images_dir)

    print("\nVerification:")
    all_ok = True
    for fname in EXPECTED_FILES:
        p = images_dir / fname
        if p.exists():
            size_kb = p.stat().st_size / 1024
            print(f"  [OK]      {fname}  ({size_kb:.0f} KB)")
        else:
            print(f"  [MISSING] {fname}")
            all_ok = False

    if all_ok:
        print(f"\nAll {len(EXPECTED_FILES)} charts generated successfully.")
    else:
        print("\nERROR: one or more charts are missing.")
        sys.exit(1)
