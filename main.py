"""
main.py — Credit Analysis & Lending Decision
=============================================
Entry point that orchestrates the full pipeline:
  1. Load Financial Data
  2. Compute Credit Ratios
  3. Assess Credit & Assign Risk Rating
  4. Structure Loan Proposal
  5. Generate Charts & Console Report
"""

import sys
from pathlib import Path

# Ensure UTF-8 output on Windows consoles
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Add project root to path so `src` package resolves
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.financial_data import load_financials
from src.ratio_analysis import analyse_ratios
from src.credit_assessment import assess_credit
from src.loan_structuring import structure_loan
from src.visualizations import generate_all_charts
from src.report_generator import generate_report


DATA_FILE = PROJECT_ROOT / "data" / "greencore_financials.json"
OUTPUT_DIR = PROJECT_ROOT / "output"


def main():
    # ── 1. Load financial data ──────────────────
    print("Loading financial data …")
    financials = load_financials(DATA_FILE)
    print(f"  ✓ Loaded {len(financials.fiscal_years)} fiscal years for "
          f"{financials.company.name}")

    # ── 2. Compute ratios ───────────────────────
    print("Computing credit ratios …")
    ratios = analyse_ratios(financials)
    print(f"  ✓ Ratios computed for {', '.join(r.year_label for r in ratios.yearly)}")

    # ── 3. Credit assessment ────────────────────
    print("Running credit assessment …")
    assessment = assess_credit(ratios)
    print(f"  ✓ Risk rating: {assessment.risk_rating} "
          f"({'Investment Grade' if assessment.investment_grade else 'Sub-IG'})")

    # ── 4. Loan structuring ─────────────────────
    print("Structuring loan proposal …")
    proposal = structure_loan(financials, ratios, assessment)
    status = "APPROVED" if proposal.approved else "DECLINED"
    print(f"  ✓ Recommendation: {status}")

    # ── 5. Generate charts ──────────────────────
    print(f"Generating charts → {OUTPUT_DIR}/ …")
    chart_paths = generate_all_charts(financials, ratios, assessment, OUTPUT_DIR)
    for p in chart_paths:
        print(f"  ✓ Saved {p}")

    # ── 6. Generate console report ──────────────
    report = generate_report(financials, ratios, assessment, proposal, chart_paths)
    print(report)


if __name__ == "__main__":
    main()
