"""
visualizations.py
-----------------
Generates Matplotlib charts for the credit analysis report.
All figures are saved as PNGs to the output/ directory.
"""

import math
from pathlib import Path
from typing import List

import matplotlib
matplotlib.use("Agg")  # non-interactive backend

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

from .ratio_analysis import RatioResults
from .credit_assessment import CreditAssessment
from .financial_data import CompanyFinancials

# ──────────────────────────────────────────────
# Style constants
# ──────────────────────────────────────────────

COLORS = {
    "primary":    "#1a73e8",
    "secondary":  "#34a853",
    "warning":    "#fbbc04",
    "danger":     "#ea4335",
    "accent":     "#4285f4",
    "dark":       "#202124",
    "light_bg":   "#f8f9fa",
}

LINE_COLORS = ["#1a73e8", "#34a853", "#ea4335", "#fbbc04"]

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor":   "#fafafa",
    "axes.grid":        True,
    "grid.alpha":       0.3,
    "grid.linestyle":   "--",
    "font.family":      "sans-serif",
    "font.size":        10,
    "axes.titlesize":   13,
    "axes.titleweight": "bold",
    "axes.labelsize":   11,
})


def _ensure_output_dir(output_dir: str | Path) -> Path:
    p = Path(output_dir)
    p.mkdir(parents=True, exist_ok=True)
    return p


# ──────────────────────────────────────────────
# 1.  Ratio trend lines
# ──────────────────────────────────────────────

def plot_ratio_trends(ratios: RatioResults, output_dir: str | Path) -> Path:
    """
    Four-panel chart showing key credit ratios over time.
    Returns the path to the saved PNG.
    """
    out = _ensure_output_dir(output_dir)
    years = [yr.year_label for yr in ratios.yearly]

    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    fig.suptitle("Credit Ratio Trends — 5-Year Analysis", fontsize=15, fontweight="bold", y=0.98)

    panels = [
        (axes[0, 0], "Debt-to-EBITDA", [yr.debt_to_ebitda for yr in ratios.yearly],
         "x",  "lower is stronger", True),
        (axes[0, 1], "Interest Coverage Ratio", [yr.interest_coverage for yr in ratios.yearly],
         "x",  "higher is stronger", False),
        (axes[1, 0], "Current Ratio", [yr.current_ratio for yr in ratios.yearly],
         "x",  "higher is stronger", False),
        (axes[1, 1], "Cash Flow Adequacy", [yr.cash_flow_adequacy for yr in ratios.yearly],
         "x",  "higher is stronger", False),
    ]

    for i, (ax, title, values, unit, note, invert_color) in enumerate(panels):
        color = LINE_COLORS[i]
        ax.plot(years, values, marker="o", linewidth=2.5, color=color,
                markersize=7, markerfacecolor="white", markeredgewidth=2,
                markeredgecolor=color)

        # Data labels
        for x, y in zip(years, values):
            if y is not None:
                ax.annotate(f"{y:.2f}{unit}",
                            (x, y), textcoords="offset points",
                            xytext=(0, 12), ha="center", fontsize=9,
                            fontweight="bold", color=color)

        ax.set_title(title)
        ax.set_ylabel(f"Ratio ({unit})")
        ax.tick_params(axis="x", rotation=0)

        # Add a subtle note
        ax.annotate(f"↑ {note}", xy=(0.02, 0.02), xycoords="axes fraction",
                    fontsize=7.5, color="#888", fontstyle="italic")

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    path = out / "ratio_trends.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


# ──────────────────────────────────────────────
# 2.  Debt composition bar chart
# ──────────────────────────────────────────────

def plot_debt_composition(financials: CompanyFinancials, output_dir: str | Path) -> Path:
    """Stacked bar chart of debt components per year."""
    out = _ensure_output_dir(output_dir)

    years = [fy.year_label for fy in financials.fiscal_years]
    short_term = [fy.balance_sheet.short_term_debt for fy in financials.fiscal_years]
    current_ltd = [fy.balance_sheet.current_portion_long_term_debt for fy in financials.fiscal_years]
    long_term = [fy.balance_sheet.long_term_debt for fy in financials.fiscal_years]
    leases = [fy.balance_sheet.lease_liabilities for fy in financials.fiscal_years]

    x = np.arange(len(years))
    width = 0.55

    fig, ax = plt.subplots(figsize=(10, 6))
    fig.suptitle("Debt Composition — 5-Year Breakdown", fontsize=15, fontweight="bold")

    bars_st = ax.bar(x, short_term, width, label="Short-Term Debt",
                     color=COLORS["primary"], edgecolor="white", linewidth=0.5)
    bars_cl = ax.bar(x, current_ltd, width, bottom=short_term,
                     label="Current Portion LTD", color=COLORS["accent"],
                     edgecolor="white", linewidth=0.5)
    bottom2 = [a + b for a, b in zip(short_term, current_ltd)]
    bars_lt = ax.bar(x, long_term, width, bottom=bottom2,
                     label="Long-Term Debt", color=COLORS["secondary"],
                     edgecolor="white", linewidth=0.5)
    bottom3 = [a + b for a, b in zip(bottom2, long_term)]
    bars_le = ax.bar(x, leases, width, bottom=bottom3,
                     label="Lease Liabilities", color=COLORS["warning"],
                     edgecolor="white", linewidth=0.5)

    # Total labels
    totals = [a + b for a, b in zip(bottom3, leases)]
    for i, total in enumerate(totals):
        ax.text(i, total + 8, f"£{total:.0f}m", ha="center", fontweight="bold",
                fontsize=9, color=COLORS["dark"])

    ax.set_xticks(x)
    ax.set_xticklabels(years)
    ax.set_ylabel("£ millions")
    ax.legend(loc="upper right", fontsize=9, framealpha=0.9)

    fig.tight_layout()
    path = out / "debt_composition.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


# ──────────────────────────────────────────────
# 3.  Risk scorecard radar chart
# ──────────────────────────────────────────────

def plot_risk_radar(assessment: CreditAssessment, output_dir: str | Path) -> Path:
    """Radar chart showing individual ratio scores (1-7 scale)."""
    out = _ensure_output_dir(output_dir)

    categories = [rs.name for rs in assessment.ratio_scores]
    scores = [rs.score for rs in assessment.ratio_scores]

    # Normalise: score 1 (best) → 1.0 on radar, score 7 (worst) → ~0.14
    normalised = [(8 - s) / 7 for s in scores]

    N = len(categories)
    angles = [n / N * 2 * math.pi for n in range(N)]
    angles += angles[:1]  # close polygon
    normalised += normalised[:1]

    fig, ax = plt.subplots(figsize=(7, 7), subplot_kw=dict(polar=True))
    fig.suptitle("Risk Scorecard — Ratio Scores", fontsize=15, fontweight="bold", y=1.0)

    ax.set_theta_offset(math.pi / 2)
    ax.set_theta_direction(-1)

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories, fontsize=10, fontweight="bold")

    ax.set_rlabel_position(30)
    ax.set_yticks([0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels(["Weak", "Below Avg", "Good", "Strong"], fontsize=8, color="#666")
    ax.set_ylim(0, 1.1)

    ax.plot(angles, normalised, "o-", linewidth=2.5, color=COLORS["primary"],
            markersize=8, markerfacecolor=COLORS["primary"])
    ax.fill(angles, normalised, alpha=0.15, color=COLORS["primary"])

    # Add score labels
    for angle, norm, score in zip(angles[:-1], normalised[:-1], scores):
        ax.annotate(f"{score}/7", xy=(angle, norm), textcoords="offset points",
                    xytext=(0, 14), ha="center", fontsize=10, fontweight="bold",
                    color=COLORS["primary"])

    # Overall rating badge
    ax.annotate(
        f"Overall: {assessment.risk_rating}",
        xy=(0.5, -0.08), xycoords="axes fraction", ha="center",
        fontsize=14, fontweight="bold",
        color="white",
        bbox=dict(
            boxstyle="round,pad=0.5",
            facecolor=COLORS["secondary"] if assessment.investment_grade else COLORS["danger"],
            edgecolor="none",
        ),
    )

    fig.tight_layout()
    path = out / "risk_radar.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


# ──────────────────────────────────────────────
# Public API
# ──────────────────────────────────────────────

def generate_all_charts(
    financials: CompanyFinancials,
    ratios: RatioResults,
    assessment: CreditAssessment,
    output_dir: str | Path = "output",
) -> List[Path]:
    """Generate all charts and return list of saved paths."""
    paths = [
        plot_ratio_trends(ratios, output_dir),
        plot_debt_composition(financials, output_dir),
        plot_risk_radar(assessment, output_dir),
    ]
    return paths
