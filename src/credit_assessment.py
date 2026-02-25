"""
credit_assessment.py
--------------------
Scores financial ratios against banking benchmarks and assigns an internal
credit risk rating on an AAA-to-CCC scale.  Includes qualitative overlay
factors (industry risk, management quality, macro environment).
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .ratio_analysis import RatioResults, YearRatios


# ──────────────────────────────────────────────
# Rating scale & benchmarks
# ──────────────────────────────────────────────

RATING_SCALE = ["AAA", "AA", "A", "BBB", "BB", "B", "CCC"]

# Thresholds for each ratio → score (1 = best, 7 = worst)
# Debt-to-EBITDA: lower is better
DEBT_EBITDA_THRESHOLDS = [
    (1.0, 1), (1.5, 2), (2.5, 3), (3.5, 4), (4.5, 5), (6.0, 6),
]
# Interest Coverage: higher is better
ICR_THRESHOLDS = [
    (10.0, 1), (6.0, 2), (4.0, 3), (2.5, 4), (1.5, 5), (1.0, 6),
]
# Current Ratio: higher is better
CURRENT_RATIO_THRESHOLDS = [
    (2.5, 1), (2.0, 2), (1.5, 3), (1.2, 4), (1.0, 5), (0.8, 6),
]
# Cash Flow Adequacy: higher is better
CFA_THRESHOLDS = [
    (3.0, 1), (2.5, 2), (2.0, 3), (1.5, 4), (1.2, 5), (1.0, 6),
]


# ──────────────────────────────────────────────
# Qualitative factors
# ──────────────────────────────────────────────

@dataclass
class QualitativeFactors:
    """Qualitative overlay adjustments (-1 to +1 notch each)."""
    industry_risk: int = 0          # -1 (favorable) to +1 (adverse)
    management_quality: int = 0     # -1 (strong) to +1 (weak)
    market_position: int = 0        # -1 (dominant) to +1 (marginal)
    macro_environment: int = 0      # -1 (tailwind) to +1 (headwind)
    country_risk: int = 0           # -1 (low risk) to +1 (high risk)

    @property
    def total_adjustment(self) -> int:
        return (
            self.industry_risk
            + self.management_quality
            + self.market_position
            + self.macro_environment
            + self.country_risk
        )

    def summary_lines(self) -> List[str]:
        labels = {
            "industry_risk": ("Industry Risk", {
                -1: "Favorable – defensive consumer staples sector",
                0: "Neutral",
                1: "Adverse – cyclical / volatile industry",
            }),
            "management_quality": ("Management Quality", {
                -1: "Strong – experienced leadership, clear strategy",
                0: "Average",
                1: "Weak – governance concerns",
            }),
            "market_position": ("Market Position", {
                -1: "Dominant – market-leading positions in UK convenience food",
                0: "Moderate",
                1: "Marginal – limited competitive moat",
            }),
            "macro_environment": ("Macro Environment", {
                -1: "Tailwind – favorable demand trends",
                0: "Neutral",
                1: "Headwind – inflationary / recessionary pressures",
            }),
            "country_risk": ("Country Risk", {
                -1: "Low – Ireland/UK, stable developed markets",
                0: "Moderate",
                1: "High – emerging or unstable markets",
            }),
        }
        lines = []
        for attr, (label, desc_map) in labels.items():
            val = getattr(self, attr)
            desc = desc_map.get(val, "N/A")
            notch = f"({val:+d} notch)" if val != 0 else "(no adjustment)"
            lines.append(f"  • {label}: {desc} {notch}")
        return lines


# ──────────────────────────────────────────────
# Scoring engine
# ──────────────────────────────────────────────

@dataclass
class RatioScore:
    name: str
    value: Optional[float]
    score: int  # 1-7
    weight: float
    weighted_score: float


@dataclass
class CreditAssessment:
    """Full credit assessment output."""
    ratio_scores: List[RatioScore] = field(default_factory=list)
    quantitative_score: float = 0.0
    qualitative_adjustment: int = 0
    final_score: float = 0.0
    risk_rating: str = ""
    rating_index: int = 0              # 0 = AAA, 6 = CCC
    investment_grade: bool = True
    qualitative: QualitativeFactors = field(default_factory=QualitativeFactors)


def _score_ratio(value: Optional[float], thresholds: list, higher_is_better: bool) -> int:
    """Map a ratio value to a 1-7 score using threshold bands."""
    if value is None:
        return 5  # default to below-average if data missing

    for threshold, score in thresholds:
        if higher_is_better and value >= threshold:
            return score
        elif not higher_is_better and value <= threshold:
            return score
    return 7  # worst bucket


def _score_to_rating(score: float) -> tuple:
    """Convert a numeric score (1-7) to a rating string and index."""
    idx = max(0, min(6, round(score) - 1))
    return RATING_SCALE[idx], idx


def assess_credit(
    ratio_results: RatioResults,
    qualitative: Optional[QualitativeFactors] = None,
) -> CreditAssessment:
    """
    Perform credit assessment on the latest fiscal year ratios with
    qualitative overlay.

    Parameters
    ----------
    ratio_results : RatioResults
        Output of ratio analysis.
    qualitative : QualitativeFactors, optional
        Qualitative adjustments; defaults to Greencore-specific factors.

    Returns
    -------
    CreditAssessment
        Complete assessment with rating.
    """
    if qualitative is None:
        # Default Greencore-specific qualitative factors
        qualitative = QualitativeFactors(
            industry_risk=-1,        # Consumer staples = defensive
            management_quality=-1,   # Experienced leadership
            market_position=-1,      # UK market leader in convenience food
            macro_environment=1,     # Post-COVID inflation pressures
            country_risk=-1,         # Ireland/UK = low risk
        )

    latest = ratio_results.latest

    # Weight allocation (must sum to 1.0)
    weights = {
        "Debt-to-EBITDA": 0.30,
        "Interest Coverage Ratio": 0.25,
        "Current Ratio": 0.20,
        "Cash Flow Adequacy": 0.25,
    }

    ratio_configs = [
        ("Debt-to-EBITDA", latest.debt_to_ebitda, DEBT_EBITDA_THRESHOLDS, False),
        ("Interest Coverage Ratio", latest.interest_coverage, ICR_THRESHOLDS, True),
        ("Current Ratio", latest.current_ratio, CURRENT_RATIO_THRESHOLDS, True),
        ("Cash Flow Adequacy", latest.cash_flow_adequacy, CFA_THRESHOLDS, True),
    ]

    ratio_scores = []
    weighted_total = 0.0

    for name, value, thresholds, higher_better in ratio_configs:
        score = _score_ratio(value, thresholds, higher_better)
        w = weights[name]
        ws = score * w
        weighted_total += ws
        ratio_scores.append(RatioScore(
            name=name, value=value, score=score, weight=w, weighted_score=ws
        ))

    # Apply qualitative overlay
    adj = qualitative.total_adjustment
    final_score = max(1.0, min(7.0, weighted_total + adj * 0.5))

    rating, idx = _score_to_rating(final_score)
    investment_grade = idx <= 3  # AAA, AA, A, BBB are investment grade

    return CreditAssessment(
        ratio_scores=ratio_scores,
        quantitative_score=round(weighted_total, 2),
        qualitative_adjustment=adj,
        final_score=round(final_score, 2),
        risk_rating=rating,
        rating_index=idx,
        investment_grade=investment_grade,
        qualitative=qualitative,
    )
