"""
ratio_analysis.py
-----------------
Calculates key credit ratios from financial statement data and provides
trend analysis across multiple fiscal years.
"""

from dataclasses import dataclass, field
from typing import List, Optional

from .financial_data import FiscalYear, CompanyFinancials


# ──────────────────────────────────────────────
# Dataclasses
# ──────────────────────────────────────────────

@dataclass
class YearRatios:
    """Credit ratios for a single fiscal year."""
    year_label: str = ""
    debt_to_ebitda: Optional[float] = None
    net_debt_to_ebitda: Optional[float] = None
    interest_coverage: Optional[float] = None
    current_ratio: Optional[float] = None
    cash_flow_adequacy: Optional[float] = None
    gross_margin: Optional[float] = None
    ebitda_margin: Optional[float] = None
    net_margin: Optional[float] = None
    debt_to_equity: Optional[float] = None
    return_on_equity: Optional[float] = None


@dataclass
class TrendAnalysis:
    """Directional trend summary for each ratio."""
    debt_to_ebitda_trend: str = ""       # "Improving", "Deteriorating", "Stable"
    interest_coverage_trend: str = ""
    current_ratio_trend: str = ""
    cash_flow_adequacy_trend: str = ""
    revenue_cagr: Optional[float] = None
    ebitda_cagr: Optional[float] = None


@dataclass
class RatioResults:
    """Complete ratio analysis across all fiscal years."""
    yearly: List[YearRatios] = field(default_factory=list)
    trend: TrendAnalysis = field(default_factory=TrendAnalysis)

    @property
    def latest(self) -> YearRatios:
        return self.yearly[-1] if self.yearly else YearRatios()


# ──────────────────────────────────────────────
# Calculation functions
# ──────────────────────────────────────────────

def _safe_div(numerator: float, denominator: float) -> Optional[float]:
    """Safely divide, returning None if denominator is zero."""
    if denominator == 0:
        return None
    return round(numerator / denominator, 2)


def compute_year_ratios(fy: FiscalYear) -> YearRatios:
    """Compute all credit ratios for a single fiscal year."""
    inc = fy.income_statement
    bs = fy.balance_sheet
    cf = fy.cash_flow

    total_debt = bs.total_debt

    return YearRatios(
        year_label=fy.year_label,
        # ── Key credit ratios ──
        debt_to_ebitda=_safe_div(total_debt, inc.ebitda),
        net_debt_to_ebitda=_safe_div(bs.net_debt, inc.ebitda),
        interest_coverage=_safe_div(inc.ebit, inc.interest_expense),
        current_ratio=_safe_div(bs.total_current_assets, bs.total_current_liabilities),
        cash_flow_adequacy=_safe_div(cf.operating_cash_flow, cf.total_debt_service),

        # ── Profitability ──
        gross_margin=_safe_div(inc.gross_profit, inc.revenue),
        ebitda_margin=_safe_div(inc.ebitda, inc.revenue),
        net_margin=_safe_div(inc.net_income, inc.revenue),

        # ── Leverage ──
        debt_to_equity=_safe_div(total_debt, bs.total_equity),
        return_on_equity=_safe_div(inc.net_income, bs.total_equity),
    )


def _determine_trend(values: List[Optional[float]], higher_is_better: bool = True) -> str:
    """
    Determine whether a ratio series is improving, deteriorating, or stable.
    Uses a simple comparison of first half average vs. second half average.
    """
    clean = [v for v in values if v is not None]
    if len(clean) < 2:
        return "Insufficient Data"

    mid = len(clean) // 2
    first_half = sum(clean[:mid]) / max(mid, 1)
    second_half = sum(clean[mid:]) / max(len(clean) - mid, 1)

    threshold = 0.05  # 5% change considered meaningful
    pct_change = (second_half - first_half) / abs(first_half) if first_half != 0 else 0

    if abs(pct_change) < threshold:
        return "Stable"

    if higher_is_better:
        return "Improving" if pct_change > 0 else "Deteriorating"
    else:
        return "Improving" if pct_change < 0 else "Deteriorating"


def _cagr(first: float, last: float, periods: int) -> Optional[float]:
    """Compound annual growth rate."""
    if first <= 0 or last <= 0 or periods <= 0:
        return None
    return round((last / first) ** (1 / periods) - 1, 4)


def compute_trend(yearly: List[YearRatios], financials: CompanyFinancials) -> TrendAnalysis:
    """Analyse trend direction for each ratio across all years."""

    trend = TrendAnalysis(
        # Debt-to-EBITDA: lower is better → higher_is_better=False
        debt_to_ebitda_trend=_determine_trend(
            [yr.debt_to_ebitda for yr in yearly], higher_is_better=False
        ),
        # ICR: higher is better
        interest_coverage_trend=_determine_trend(
            [yr.interest_coverage for yr in yearly], higher_is_better=True
        ),
        # Current ratio: higher is better
        current_ratio_trend=_determine_trend(
            [yr.current_ratio for yr in yearly], higher_is_better=True
        ),
        # Cash flow adequacy: higher is better
        cash_flow_adequacy_trend=_determine_trend(
            [yr.cash_flow_adequacy for yr in yearly], higher_is_better=True
        ),
    )

    # CAGR calculations
    fys = financials.fiscal_years
    if len(fys) >= 2:
        n = len(fys) - 1
        trend.revenue_cagr = _cagr(
            fys[0].income_statement.revenue, fys[-1].income_statement.revenue, n
        )
        trend.ebitda_cagr = _cagr(
            fys[0].income_statement.ebitda, fys[-1].income_statement.ebitda, n
        )

    return trend


# ──────────────────────────────────────────────
# Public API
# ──────────────────────────────────────────────

def analyse_ratios(financials: CompanyFinancials) -> RatioResults:
    """
    Run full ratio analysis across all fiscal years.

    Parameters
    ----------
    financials : CompanyFinancials
        Loaded financial data.

    Returns
    -------
    RatioResults
        Yearly ratios and trend analysis.
    """
    yearly = [compute_year_ratios(fy) for fy in financials.fiscal_years]
    trend = compute_trend(yearly, financials)
    return RatioResults(yearly=yearly, trend=trend)
