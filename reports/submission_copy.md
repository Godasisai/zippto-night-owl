# India AI Open Round 2 — Submission Copy & Deployment Checklist

## "What you built, in 3 lines" (571/600 characters)

```text
Built an end-to-end Zippto Night Owl analysis (SQLite, pure SQL, Python, Streamlit, PDF report) cleaning 340,249 raw rows to 316,981 delivered orders—fixing 3,702 cross-system duplicates, 102,224 UTC timestamps, 13 city variants, 900 test orders, and 10,005 refunds. Found Night Owl loses Rs 6.32L (-Rs 21.52/order): HYD/GUR drive 83.8% of losses while free delivery's +14.85% lift faded to -0.03% by W16 with zero daytime halo. Recommends ending free delivery & keeping BLR+MUM (+Rs 69.3K/8 wk), plus What-If simulator, 4-wk forecast (4.61% MAPE), and Ask-the-Data chat.
```

## Quick Deployment Steps (Takes ~5 minutes)

1. **Create a NEW public GitHub repo** (e.g., `zippto-night-owl`) created after 21 Dec 2026, 12 AM IST.
2. Push this folder (note: `data/zippto.db` is ignored via `.gitignore` since it is large; `data/processed/*.parquet` + JSON/CSV files are lightweight and commit cleanly so Streamlit Community Cloud runs instantly!):
   ```bash
   cd "c:\Users\hp\Downloads\zippto-night-owl"
   git init
   git add .
   git commit -m "Zippto Night Owl: cleaning pipeline, SQL, analytics, Streamlit dashboard, CFO memo & report"
   git branch -M main
   git remote add origin https://github.com/<YOUR_USERNAME>/zippto-night-owl.git
   git push -u origin main
   ```
   *(Tip: Check commits spread cleanly — the evaluation checklist mentions commits across the build period.)*
3. **Deploy live Streamlit Dashboard (free, public, no login required):**
   - Visit https://share.streamlit.io → Sign in with GitHub → **New app**
   - Repo: `<YOUR_USERNAME>/zippto-night-owl` | Branch: `main` | Main file path: `app/app.py`
   - Click **Deploy** → Verify the public URL opens cleanly in an **incognito window** with all filters & tabs working!
4. **Report Link (public, no login):**
   - Use the raw/viewer link to `reports/zippto_night_owl_report.pdf` in your public GitHub repo (OR upload it to Google Drive set to *"Anyone with the link can view"*).
5. **Pre-submit check:**
   - [ ] Repo is public, created after 21 Dec 12 AM IST
   - [ ] Live dashboard opens in incognito without login, filters & Ask-the-Data chat work
   - [ ] Report opens without login and includes 1-page CFO memo + all 12 Qs + SQL
   - [ ] Queries in `sql/02_12_questions.sql` match the report numbers verbatim
