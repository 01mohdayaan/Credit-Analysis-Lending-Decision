# Credit Analysis & Lending Decision — Greencore Group plc

A Python-based credit analysis tool that evaluates **Greencore Group plc** (an Irish mid-market convenience food company) for a hypothetical lending decision by Investment Banking division of a bank.

## What It Does

1. **Loads** 5 years of audited financial data (FY2019 – FY2023)
2. **Computes** key credit ratios:
   - Debt-to-EBITDA
   - Interest Coverage Ratio (ICR)
   - Current Ratio
   - Cash Flow Adequacy
3. **Assigns** an internal risk rating (AAA → CCC scale)
4. **Recommends** whether bank should extend credit, with a proposed loan structure
5. **Generates** a formatted console report and Matplotlib charts in `output/`

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the analysis
python main.py
```

## Project Structure

```
credit-analysis/
├── main.py                  # Entry point
├── requirements.txt
├── data/
│   └── greencore_financials.json
├── src/
│   ├── financial_data.py    # Data loading & models
│   ├── ratio_analysis.py    # Ratio calculations
│   ├── credit_assessment.py # Risk scoring & rating
│   ├── loan_structuring.py  # Loan proposal engine
│   ├── visualizations.py    # Matplotlib charts
│   └── report_generator.py  # Console report
└── output/                  # Generated charts (auto-created)
```

## Company Profile

**Greencore Group plc** is an Irish convenience food manufacturer headquartered in Dublin, listed on the London Stock Exchange. It is one of the largest producers of convenience foods in the UK, with annual revenues exceeding £1.5 billion. The company operates in food-to-go, ready meals, and other convenience food categories.

## Output

Running `python main.py` produces:
- A detailed console report with ratio tables, risk scorecard, and loan recommendation
- Charts saved to `output/`:
  - `ratio_trends.png` — 5-year ratio trend lines
  - `debt_composition.png` — Debt structure breakdown
  - `risk_radar.png` — Risk scorecard radar chart

## Relevance to Citi Banking Analyst Role

This project directly demonstrates skills in:
- **Credit approvals** — structured risk assessment methodology
- **Financial modeling** — ratio analysis from raw financials
- **Underwriting** — loan structuring with covenants and pricing
