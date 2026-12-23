# 🦉 Zippto Night Owl: Are Late-Night Orders Making or Losing Money?

**India AI Open · Round 2 · Data Analyst (Gen AI) · Build**

> **Executive Verdict:** Keep Night Owl running in **Bengaluru & Mumbai**, **end the free-delivery subsidy immediately** (restore ₹25 fee), and **pause night operations in Gurugram & Hyderabad** (or pilot consolidating 4 → 2 stores each). Turns Night Owl from **−₹6.32 L loss (−₹21.52/order)** into **+₹69.3 K profit (+₹3.90/order) per 8 weeks** (~+₹45.6 L annualised swing).

## Deliverables

- **1-Page CFO Memo & Full PDF Report:** [`reports/zippto_night_owl_report.pdf`](reports/zippto_night_owl_report.pdf)
- **Standalone CFO Memo (Markdown):** [`reports/cfo_memo.md`](reports/cfo_memo.md)
- **Full Technical Report (Markdown):** [`reports/zippto_night_owl_report.md`](reports/zippto_night_owl_report.md)
- **Interactive Dashboard + Ask the Data Chat:** [`app/app.py`](app/app.py) *(Streamlit + Plotly, zero login, zero API key required)*
- **Executable SQL (12 Questions, Cleaning, Unit Economics, Experiment):** [`sql/`](sql/)
- **Reproducible Python Pipeline:** [`scripts/`](scripts/)

## Key Findings Summary

| Area | Headline Result |
|---|---|
| **Data Quality (M1)** | 340,249 raw rows → **316,981 clean delivered orders**. Removed 3,702 duplicate `order_id`s (1,133 exact + 2,569 cross-system), 900 unique QA test orders, linked 10,005 `-R` refund rows, excluded 8,661 cancelled orders. Fixed 102,224 UTC timestamps (preventing **17,710** night/day flips) and 13 city spelling variants. |
| **Unit Economics (M2)** | Night orders earn **+₹48.71/order** before fixed store cost (`+₹61.99` in control; `+₹37.26` free delivery), but **₹20.61 L fixed night-store cost** pushes net CM to **−₹21.52/order** (vs **+₹97.17** day). Hyderabad (**−₹52.14**) & Gurugram (**−₹50.65**) drive **83.8%** of total losses. |
| **Experiment (M4)** | SRM **PASS** (`p = 0.3389`), covariates balanced. Pooled lift **+14.85%** (`p = 1.66e-10`), **but decayed from +36.6% (W9) to −0.03% (W16, `p = 0.994`)**. Slope: **−4.26 pp/week** (`R² = 0.815`). Flat AOV (+₹0.99, `p = 0.71`), flat conversion (+0.35 pp, `p = 0.38`), **−₹129.20 CM destroyed per incremental order**. |
| **Bonus: Halo Effect** | **No daytime habit lift.** DiD within-user change = `−0.053` orders (`p = 0.089`); randomised ITT = `+0.033` orders (`p = 0.275`). |
| **Bonus: Forecast** | OLS seasonal model (backtest **MAPE = 4.61%**) projects **13,433 night orders** over Weeks 17–20 (`479.8/day`, slope `−1.05/day`). |

## Repository Structure

```text
zippto-night-owl/
├── app/
│   └── app.py                         # Streamlit dashboard (6 tabs incl. What-If & Ask the Data chat)
├── data/
│   └── processed/                     # Clean Parquet, summary CSVs & verified JSONs (committed for cloud deploy)
├── reports/
│   ├── zippto_night_owl_report.pdf    # Page 1 = standalone CFO Memo; Pages 2-4+ = full report & SQL
│   ├── zippto_night_owl_report.md     # Full Markdown report
│   ├── cfo_memo.md                    # Standalone 1-page CFO memo
│   └── submission_copy.md             # 3-line summary + deployment checklist
├── scripts/
│   ├── audit_data.py                  # Full raw data profiling
│   ├── build_pipeline.py              # Cleaning pipeline, SQLite DB builder & SQL verifier
│   ├── analyze_all.py                 # Unit economics, A/B stats, halo DiD & 4-week forecast
│   └── generate_report.py             # Automated PDF & Markdown report generator
├── sql/
│   ├── 01_cleaning_pipeline.sql       # SQL cleaning reference
│   ├── 02_12_questions.sql            # All 12 business questions (executed verbatim on zippto.db)
│   ├── 03_unit_economics.sql          # Hour-band, city & store-night unit economics SQL
│   └── 04_experiment_readout.sql      # SRM, outcomes & weekly novelty SQL
├── requirements.txt
└── README.md
```

## Quickstart (Run Locally)

```bash
pip install -r requirements.txt
streamlit run app/app.py
```

To rebuild the SQLite DB, Parquet files, statistical outputs, and PDF report from the raw Zippto v1.1 dataset:

```bash
python scripts/build_pipeline.py
python scripts/analyze_all.py
python scripts/generate_report.py
```
