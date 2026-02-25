"""
report_generator.py
-------------------
Generates a formatted console report with tables summarizing the full
credit analysis: company overview, ratio table, risk scorecard, and
lending recommendation with proposed term sheet.
"""

from typing import List
from tabulate import tabulate

from .financial_data import CompanyFinancials
from .ratio_analysis import RatioResults
from .credit_assessment import CreditAssessment
from .loan_structuring import LoanProposal


# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────

_WIDTH = 80
_SEP = "═" * _WIDTH
_THIN = "─" * _WIDTH


def _header(title: str) -> str:
    return f"\n{_SEP}\n  {title}\n{_SEP}"


def _sub(title: str) -> str:
    return f"\n{_THIN}\n  {title}\n{_THIN}"


def _fmt(value, unit="", decimals=2) -> str:
    if value is None:
        return "N/A"
    if isinstance(value, float):
        return f"{value:.{decimals}f}{unit}"
    return str(value)


# ──────────────────────────────────────────────
# Section builders
# ──────────────────────────────────────────────

def _company_overview(financials: CompanyFinancials) -> str:
    c = financials.company
    latest = financials.fiscal_years[-1]
    lines = [
        _header("COMPANY OVERVIEW"),
        f"  Company       : {c.name}",
        f"  Ticker        : {c.ticker}",
        f"  Sector        : {c.sector}",
        f"  HQ            : {c.headquarters}",
        f"  Listing       : {c.listing}",
        f"  Employees     : {c.employees:,}",
        f"  Currency      : {c.currency.replace('_', ' ')}",
        "",
        f"  Description   : {c.description}",
        "",
        f"  Latest Revenue    : £{latest.income_statement.revenue:,.0f}m",
        f"  Latest EBITDA     : £{latest.income_statement.ebitda:,.0f}m",
        f"  Latest Net Income : £{latest.income_statement.net_income:,.0f}m",
        f"  Total Assets      : £{latest.balance_sheet.total_assets:,.0f}m",
        f"  Total Debt        : £{latest.balance_sheet.total_debt:,.0f}m",
    ]
    return "\n".join(lines)


def _financial_highlights(financials: CompanyFinancials) -> str:
    """Income statement summary across years."""
    rows = []
    for fy in financials.fiscal_years:
        inc = fy.income_statement
        rows.append([
            fy.year_label,
            f"£{inc.revenue:,.0f}m",
            f"£{inc.gross_profit:,.0f}m",
            f"£{inc.ebitda:,.0f}m",
            f"£{inc.ebit:,.0f}m",
            f"£{inc.net_income:,.0f}m",
        ])

    table = tabulate(
        rows,
        headers=["Year", "Revenue", "Gross Profit", "EBITDA", "EBIT", "Net Income"],
        tablefmt="simple_outline",
        stralign="right",
    )
    return _sub("FINANCIAL HIGHLIGHTS") + "\n" + table


def _ratio_table(ratios: RatioResults) -> str:
    """Formatted ratio comparison table."""
    rows = []
    for yr in ratios.yearly:
        rows.append([
            yr.year_label,
            _fmt(yr.debt_to_ebitda, "x"),
            _fmt(yr.net_debt_to_ebitda, "x"),
            _fmt(yr.interest_coverage, "x"),
            _fmt(yr.current_ratio, "x"),
            _fmt(yr.cash_flow_adequacy, "x"),
            f"{yr.ebitda_margin * 100:.1f}%" if yr.ebitda_margin else "N/A",
        ])

    table = tabulate(
        rows,
        headers=[
            "Year", "Debt/EBITDA", "Net Debt/EBITDA", "ICR",
            "Current Ratio", "CF Adequacy", "EBITDA Margin"
        ],
        tablefmt="simple_outline",
        stralign="right",
    )

    trend = ratios.trend
    trend_lines = [
        "",
        "  Trend Summary:",
        f"    Debt-to-EBITDA     : {trend.debt_to_ebitda_trend}",
        f"    Interest Coverage  : {trend.interest_coverage_trend}",
        f"    Current Ratio      : {trend.current_ratio_trend}",
        f"    Cash Flow Adequacy : {trend.cash_flow_adequacy_trend}",
    ]
    if trend.revenue_cagr is not None:
        trend_lines.append(f"    Revenue CAGR       : {trend.revenue_cagr:.1%}")
    if trend.ebitda_cagr is not None:
        trend_lines.append(f"    EBITDA CAGR        : {trend.ebitda_cagr:.1%}")

    return _sub("RATIO ANALYSIS") + "\n" + table + "\n".join(trend_lines)


def _risk_scorecard(assessment: CreditAssessment) -> str:
    """Risk rating breakdown."""
    rows = []
    for rs in assessment.ratio_scores:
        rows.append([
            rs.name,
            _fmt(rs.value, "x") if rs.value else "N/A",
            f"{rs.score}/7",
            f"{rs.weight:.0%}",
            f"{rs.weighted_score:.2f}",
        ])

    table = tabulate(
        rows,
        headers=["Ratio", "Value", "Score", "Weight", "Weighted"],
        tablefmt="simple_outline",
        stralign="right",
    )

    grade_label = "Investment Grade" if assessment.investment_grade else "Sub-Investment Grade"

    lines = [
        _sub("CREDIT RISK SCORECARD"),
        table,
        "",
        f"  Quantitative Score       : {assessment.quantitative_score:.2f} / 7.00",
        f"  Qualitative Adjustment   : {assessment.qualitative_adjustment:+d} notch(es)",
        f"  Final Composite Score    : {assessment.final_score:.2f} / 7.00",
        f"  Internal Risk Rating     : {assessment.risk_rating} ({grade_label})",
        "",
        "  Qualitative Factors:",
    ]
    lines.extend(assessment.qualitative.summary_lines())

    return "\n".join(lines)


def _loan_recommendation(proposal: LoanProposal) -> str:
    """Lending recommendation and term sheet."""
    status = "✅ APPROVED" if proposal.approved else "❌ DECLINED"
    lines = [
        _header(f"LENDING RECOMMENDATION — {status}"),
    ]

    for j in proposal.justification:
        lines.append(f"  • {j}")

    if proposal.approved:
        lines.append("")
        lines.append(_sub("PROPOSED TERM SHEET"))

        terms = [
            ["Facility Type", proposal.facility_type],
            ["Facility Amount", f"£{proposal.facility_amount_gbp_m:.0f}m"],
            ["Tenor", f"{proposal.tenor_years} years"],
            ["Pricing (over SONIA)", f"+{proposal.pricing_spread_pct:.2f}%"],
            ["Arrangement Fee", f"{proposal.arrangement_fee_pct:.2f}%"],
            ["Commitment Fee", f"{proposal.commitment_fee_pct:.2f}%"],
            ["Amortisation", proposal.amortisation],
            ["Security", proposal.security],
            ["Max Debt Capacity", f"£{proposal.max_debt_capacity_gbp_m:.0f}m (at 3.0x EBITDA)"],
        ]
        lines.append(tabulate(terms, tablefmt="simple_outline"))

        if proposal.covenants:
            lines.append("")
            lines.append("  Financial Covenants:")
            cov_rows = [
                [c.name, c.metric, c.threshold, c.test_frequency]
                for c in proposal.covenants
            ]
            lines.append(tabulate(
                cov_rows,
                headers=["Covenant", "Metric", "Threshold", "Frequency"],
                tablefmt="simple_outline",
            ))

    return "\n".join(lines)


# ──────────────────────────────────────────────
# Public API
# ──────────────────────────────────────────────

def generate_report(
    financials: CompanyFinancials,
    ratios: RatioResults,
    assessment: CreditAssessment,
    proposal: LoanProposal,
    chart_paths: list | None = None,
) -> str:
    """
    Build and return the full console report as a string.

    Parameters
    ----------
    financials, ratios, assessment, proposal
        Outputs from previous analysis stages.
    chart_paths : list of Path, optional
        Paths to generated chart files (reported at the end).

    Returns
    -------
    str
        The formatted report.
    """
    sections = [
        "",
        "╔" + "═" * (_WIDTH - 2) + "╗",
        "║" + "  CREDIT ANALYSIS & LENDING DECISION REPORT  ".center(_WIDTH - 2) + "║",
        "║" + f"  {financials.company.name}  ".center(_WIDTH - 2) + "║",
        "╚" + "═" * (_WIDTH - 2) + "╝",
        "",
        _company_overview(financials),
        _financial_highlights(financials),
        _ratio_table(ratios),
        _risk_scorecard(assessment),
        _loan_recommendation(proposal),
    ]

    if chart_paths:
        sections.append("")
        sections.append(_sub("GENERATED CHARTS"))
        for p in chart_paths:
            sections.append(f"  📊 {p}")

    sections.append("")
    sections.append(_SEP)
    sections.append("  End of Report")
    sections.append(_SEP)
    sections.append("")

    return "\n".join(sections)
