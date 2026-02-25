"""
financial_data.py
-----------------
Loads and structures financial statement data from JSON.
Provides dataclasses for typed access to income statement, balance sheet,
and cash flow items for each fiscal year.
"""

import json
from dataclasses import dataclass, field
from typing import Dict, List
from pathlib import Path


# ──────────────────────────────────────────────
# Dataclasses
# ──────────────────────────────────────────────

@dataclass
class IncomeStatement:
    revenue: float = 0.0
    cost_of_goods_sold: float = 0.0
    gross_profit: float = 0.0
    operating_expenses: float = 0.0
    depreciation_amortization: float = 0.0
    ebit: float = 0.0
    ebitda: float = 0.0
    interest_expense: float = 0.0
    pretax_income: float = 0.0
    tax_expense: float = 0.0
    net_income: float = 0.0


@dataclass
class BalanceSheet:
    cash_and_equivalents: float = 0.0
    accounts_receivable: float = 0.0
    inventories: float = 0.0
    other_current_assets: float = 0.0
    total_current_assets: float = 0.0
    property_plant_equipment: float = 0.0
    goodwill_intangibles: float = 0.0
    other_non_current_assets: float = 0.0
    total_assets: float = 0.0
    accounts_payable: float = 0.0
    short_term_debt: float = 0.0
    current_portion_long_term_debt: float = 0.0
    other_current_liabilities: float = 0.0
    total_current_liabilities: float = 0.0
    long_term_debt: float = 0.0
    lease_liabilities: float = 0.0
    other_non_current_liabilities: float = 0.0
    total_liabilities: float = 0.0
    total_equity: float = 0.0

    @property
    def total_debt(self) -> float:
        """Short-term debt + current portion of LTD + long-term debt."""
        return self.short_term_debt + self.current_portion_long_term_debt + self.long_term_debt

    @property
    def total_debt_with_leases(self) -> float:
        """Total debt including lease liabilities."""
        return self.total_debt + self.lease_liabilities

    @property
    def net_debt(self) -> float:
        """Total debt minus cash."""
        return self.total_debt - self.cash_and_equivalents


@dataclass
class CashFlow:
    operating_cash_flow: float = 0.0
    capital_expenditure: float = 0.0
    free_cash_flow: float = 0.0
    debt_repayments: float = 0.0
    dividends_paid: float = 0.0
    total_debt_service: float = 0.0


@dataclass
class FiscalYear:
    year_label: str = ""
    fiscal_year_end: str = ""
    income_statement: IncomeStatement = field(default_factory=IncomeStatement)
    balance_sheet: BalanceSheet = field(default_factory=BalanceSheet)
    cash_flow: CashFlow = field(default_factory=CashFlow)


@dataclass
class CompanyInfo:
    name: str = ""
    ticker: str = ""
    sector: str = ""
    headquarters: str = ""
    listing: str = ""
    description: str = ""
    employees: int = 0
    currency: str = ""


@dataclass
class CompanyFinancials:
    company: CompanyInfo = field(default_factory=CompanyInfo)
    fiscal_years: List[FiscalYear] = field(default_factory=list)

    @property
    def year_labels(self) -> List[str]:
        return [fy.year_label for fy in self.fiscal_years]


# ──────────────────────────────────────────────
# Loader
# ──────────────────────────────────────────────

def _build_dataclass(cls, data: dict):
    """Instantiate a dataclass from a dict, ignoring unknown keys."""
    valid_keys = {f.name for f in cls.__dataclass_fields__.values()}
    filtered = {k: v for k, v in data.items() if k in valid_keys}
    return cls(**filtered)


def load_financials(path: str | Path) -> CompanyFinancials:
    """
    Load company financial data from a JSON file.

    Parameters
    ----------
    path : str or Path
        Path to the JSON file containing financial data.

    Returns
    -------
    CompanyFinancials
        Structured financial data for the company.
    """
    path = Path(path)
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)

    company = _build_dataclass(CompanyInfo, raw.get("company", {}))

    fiscal_years: List[FiscalYear] = []
    for year_label, year_data in sorted(raw.get("financials", {}).items()):
        fy = FiscalYear(
            year_label=year_label,
            fiscal_year_end=year_data.get("fiscal_year_end", ""),
            income_statement=_build_dataclass(
                IncomeStatement, year_data.get("income_statement", {})
            ),
            balance_sheet=_build_dataclass(
                BalanceSheet, year_data.get("balance_sheet", {})
            ),
            cash_flow=_build_dataclass(
                CashFlow, year_data.get("cash_flow", {})
            ),
        )
        fiscal_years.append(fy)

    return CompanyFinancials(company=company, fiscal_years=fiscal_years)
