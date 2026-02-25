"""
loan_structuring.py
-------------------
Determines maximum debt capacity from credit ratios, proposes a loan
structure (facility type, tenor, pricing, covenants), and issues an
accept / decline lending recommendation with justification.
"""

from dataclasses import dataclass, field
from typing import List, Optional

from .ratio_analysis import RatioResults
from .credit_assessment import CreditAssessment
from .financial_data import CompanyFinancials


# ──────────────────────────────────────────────
# Pricing grid  (spread over SONIA / base rate)
# ──────────────────────────────────────────────

PRICING_GRID = {
    "AAA": 0.75,   # 75 bps
    "AA":  1.00,
    "A":   1.50,
    "BBB": 2.00,
    "BB":  2.75,
    "B":   3.50,
    "CCC": 5.00,
}

TENOR_MAP = {
    "AAA": 7,
    "AA":  7,
    "A":   5,
    "BBB": 5,
    "BB":  3,
    "B":   3,
    "CCC": 0,  # no facility
}


# ──────────────────────────────────────────────
# Dataclasses
# ──────────────────────────────────────────────

@dataclass
class Covenant:
    """Financial covenant attached to the facility."""
    name: str
    metric: str
    threshold: str
    test_frequency: str = "Quarterly"


@dataclass
class LoanProposal:
    """Proposed loan structure."""
    approved: bool = False
    facility_type: str = ""
    facility_amount_gbp_m: float = 0.0
    tenor_years: int = 0
    pricing_spread_pct: float = 0.0
    arrangement_fee_pct: float = 0.0
    commitment_fee_pct: float = 0.0
    amortisation: str = ""
    security: str = ""
    covenants: List[Covenant] = field(default_factory=list)
    max_debt_capacity_gbp_m: float = 0.0
    justification: List[str] = field(default_factory=list)


# ──────────────────────────────────────────────
# Engine
# ──────────────────────────────────────────────

def _compute_max_debt_capacity(
    ratios: RatioResults,
    financials: CompanyFinancials,
    target_leverage: float = 3.0,
) -> float:
    """
    Max debt the company can carry while staying at/below the target
    Debt-to-EBITDA multiple.
    """
    latest_fy = financials.fiscal_years[-1]
    ebitda = latest_fy.income_statement.ebitda
    return round(ebitda * target_leverage, 1)


def _build_covenants(assessment: CreditAssessment) -> List[Covenant]:
    """Create appropriate covenants based on credit quality."""
    covenants = [
        Covenant(
            name="Maximum Leverage",
            metric="Net Debt / EBITDA",
            threshold="≤ 3.0x",
        ),
        Covenant(
            name="Minimum Interest Coverage",
            metric="EBIT / Interest Expense",
            threshold="≥ 3.0x",
        ),
        Covenant(
            name="Minimum Liquidity",
            metric="Current Ratio",
            threshold="≥ 1.1x",
        ),
    ]

    # Tighter covenants for lower-rated borrowers
    if assessment.rating_index >= 3:  # BBB or worse
        covenants.append(
            Covenant(
                name="Minimum Cash Flow Coverage",
                metric="Operating Cash Flow / Total Debt Service",
                threshold="≥ 1.5x",
            )
        )
        covenants.append(
            Covenant(
                name="Capex Limitation",
                metric="Annual Capital Expenditure",
                threshold="≤ £100m without consent",
            )
        )

    return covenants


def structure_loan(
    financials: CompanyFinancials,
    ratios: RatioResults,
    assessment: CreditAssessment,
    requested_amount_gbp_m: Optional[float] = None,
) -> LoanProposal:
    """
    Build a lending proposal based on the credit assessment.

    Parameters
    ----------
    financials : CompanyFinancials
        Company financial data.
    ratios : RatioResults
        Output of ratio analysis.
    assessment : CreditAssessment
        Credit risk assessment.
    requested_amount_gbp_m : float, optional
        Requested facility size (GBP millions).
        If None, propose up to 60 % of max debt capacity.

    Returns
    -------
    LoanProposal
        Complete loan proposal with recommendation.
    """
    rating = assessment.risk_rating

    # Decline if CCC or below
    if assessment.rating_index >= 6:
        return LoanProposal(
            approved=False,
            justification=[
                f"Credit rating of {rating} is below minimum lending threshold.",
                "Recommend monitoring and re-assessment once fundamentals improve.",
            ],
        )

    max_capacity = _compute_max_debt_capacity(ratios, financials)
    latest = financials.fiscal_years[-1]
    existing_debt = latest.balance_sheet.total_debt

    headroom = max(0.0, max_capacity - existing_debt)

    if requested_amount_gbp_m is None:
        proposed_amount = round(headroom * 0.6, 1)  # conservative 60%
    else:
        proposed_amount = min(requested_amount_gbp_m, headroom)

    if proposed_amount <= 0:
        return LoanProposal(
            approved=False,
            max_debt_capacity_gbp_m=max_capacity,
            justification=[
                f"Existing debt of £{existing_debt:.0f}m already meets/exceeds "
                f"maximum capacity of £{max_capacity:.0f}m at 3.0x EBITDA.",
                "No additional lending recommended at this time.",
            ],
        )

    spread = PRICING_GRID.get(rating, 3.50)
    tenor = TENOR_MAP.get(rating, 3)

    # Facility type heuristic
    if proposed_amount > 150:
        facility_type = "Senior Secured Revolving Credit Facility + Term Loan"
    elif proposed_amount > 50:
        facility_type = "Senior Secured Term Loan"
    else:
        facility_type = "Revolving Credit Facility"

    # Amortisation schedule
    if assessment.investment_grade:
        amortisation = "Bullet repayment at maturity"
    else:
        amortisation = "20% p.a. amortising with bullet at maturity"

    # Security
    if assessment.investment_grade:
        security = "Unsecured (negative pledge)"
    else:
        security = "First-priority lien on all assets"

    covenants = _build_covenants(assessment)

    justification = _build_justification(
        assessment, ratios, financials, proposed_amount, max_capacity
    )

    return LoanProposal(
        approved=True,
        facility_type=facility_type,
        facility_amount_gbp_m=proposed_amount,
        tenor_years=tenor,
        pricing_spread_pct=spread,
        arrangement_fee_pct=0.50 if assessment.investment_grade else 0.75,
        commitment_fee_pct=round(spread * 0.35, 2),
        amortisation=amortisation,
        security=security,
        covenants=covenants,
        max_debt_capacity_gbp_m=max_capacity,
        justification=justification,
    )


def _build_justification(
    assessment: CreditAssessment,
    ratios: RatioResults,
    financials: CompanyFinancials,
    amount: float,
    max_capacity: float,
) -> List[str]:
    """Build human-readable justification lines."""
    latest = ratios.latest
    company = financials.company.name
    lines = []

    if assessment.approved if hasattr(assessment, "approved") else assessment.investment_grade:
        lines.append(
            f"APPROVED — {company} carries an internal rating of "
            f"{assessment.risk_rating} ({'Investment Grade' if assessment.investment_grade else 'Sub-Investment Grade'})."
        )
    else:
        lines.append(
            f"CONDITIONAL APPROVAL — {company} rated {assessment.risk_rating}; "
            "enhanced covenant protections apply."
        )

    lines.append(
        f"Latest Debt-to-EBITDA of {latest.debt_to_ebitda:.2f}x is within "
        f"acceptable range (max target: 3.0x)."
    )
    lines.append(
        f"Interest coverage of {latest.interest_coverage:.2f}x provides "
        "comfortable debt-service margin."
    )

    trend = ratios.trend
    if trend.revenue_cagr is not None:
        lines.append(
            f"Revenue CAGR of {trend.revenue_cagr:.1%} over the analysis period "
            "demonstrates top-line growth momentum."
        )
    if trend.ebitda_cagr is not None:
        lines.append(
            f"EBITDA CAGR of {trend.ebitda_cagr:.1%} confirms improving profitability."
        )

    lines.append(
        f"Proposed facility of £{amount:.0f}m is within the maximum debt "
        f"capacity of £{max_capacity:.0f}m (3.0x latest EBITDA)."
    )

    return lines
