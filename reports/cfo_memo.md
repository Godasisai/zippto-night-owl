# Zippto Night Owl — 1-Page CFO Memo (M6)

**To:** CFO & Growth Lead | **From:** SAI (Data Analyst, Build Track) | **Date:** 23 December 2026
**Scope:** 28 Sep – 22 Nov 2026 (Weeks 9–16, IST) · **316,981** clean delivered orders (16 weeks total)

> **Decision: Keep Night Owl alive, end Free Delivery immediately, and pause Gurugram & Hyderabad night ops (or pilot consolidating 4 → 2 stores each).**
> Restoring the ₹25 night fee everywhere and focusing on Bengaluru & Mumbai swings Night Owl from **−₹6.32 L loss (−₹21.52/order)** to **+₹69.3 K profit (+₹3.90/order) per 8 weeks** — a **+₹7.01 L turnaround (~+₹45.6 L annualised)**.

## 3 Pieces of Evidence

1. **Night orders are variable-positive — fixed store-night costs in two low-density cities create the loss.**
   Every night order earns **+₹48.71** before fixed store cost (`+₹61.99` in control at ₹25 fee; `+₹37.26` in free delivery). Fixed store-night costs of **₹20.61 L** (`₹2,300 × 16 stores × 56 nights = ₹70.23/order`) drive net CM to **−₹21.52/order** (vs `+₹97.17` daytime). **Hyderabad (−₹52.14/order, 22.6 orders/store-night)** and **Gurugram (−₹50.65/order, 23.4)** generate **83.8% (`₹5.29 L / ₹6.32 L`)** of total losses, while **Bengaluru (−₹1.77/order, 45.0)** and **Mumbai (−₹9.41/order, 40.1)** already sit at/above the **37.1 orders/store-night** control breakeven.

2. **Free Delivery's pooled `+14.85%` lift completely decayed to zero by Week 16 while destroying margin.**
   Randomisation passed cleanly (SRM `p = 0.3389`, all pre-launch covariates balanced, 100% compliance). Yet weekly lift decayed from **`+36.6%` (W9)** → `+27.2%` (W10) → `+12.0%` (W11) → `+14.4%` (W12) → `+10.2%` (W13) → `+12.5%` (W14) → `+7.5%` (W15, `p = 0.062`) → **`−0.03%` (W16, `p = 0.994`)** — slope **−4.26 pp/week (`R² = 0.815, p = 0.0022`)**. AOV was flat (`+₹0.99, p = 0.71`) and conversion was flat (`+0.35 pp, p = 0.38`), while sacrificing ₹25/order destroyed **−₹129.20 CM per incremental order** (`−₹2.63 L` total pre-store cost).

3. **No daytime "habit / halo" effect justifies subsidising nights.**
   Naive post-launch day orders are virtually identical (`3.439` vs `3.437, p = 0.96`). Within-user DiD change is slightly negative (`−0.053` orders, `p = 0.089`), and the randomised experiment ITT on day orders is statistically zero (`+0.033` orders/user, `p = 0.275`).

## 8-Week Strategic Scenarios

| Scenario | 8-Wk Orders | Fixed Store Cost | 8-Wk Total CM | CM / Order |
|---|---:|---:|---:|---:|
| Status Quo (50% free del, 16 stores) | 29,343 | ₹2,060,800 | ₹-631,513 | ₹-21.52 |
| A: End Free Delivery (₹25 fee, 16 stores) | 27,309 | ₹2,060,800 | ₹-368,029 | ₹-13.48 |
| B: Recommended — ₹25 fee, BLR+MUM only (8 stores) | 17,773 | ₹1,030,400 | ₹69,344 | ₹3.90 |
| C: ₹25 fee, BLR+MUM (4 each) + GUR+HYD (2 each, 85% vol) | 25,879 | ₹1,545,600 | ₹58,217 | ₹2.25 |
| D: ₹35 fee, BLR+MUM only (95% vol elasticity) | 16,884 | ₹1,030,400 | ₹183,200 | ₹10.85 |

## Key Risks & Mitigations
- **Churn risk:** Repeat rate is 88.1% (free delivery) vs 83.3% (control). Sunset with 7-day notice and test a minimum-basket waiver (e.g. ₹499+) rather than blanket free delivery.
- **SLA illusion & radius stretch:** Night on-time % (80.31%) beats day (66.58%) only because night promises **15 min** (actual 12.51m) vs day's **10 min** (actual 9.12m). Track actual delivery minutes during any GUR/HYD store consolidation.
- **Refund leakage:** Night refund GMV rate is 1.50× day (2.72% vs 1.81%). Under 22% refund margin loss, CM drops −₹2.84/ord; under 100% write-off, −₹34.44/ord. Audit root causes immediately.
- **Trend cool-down:** Forecast (MAPE 4.61%) shows −1.05 orders/day slope. BLR (39.7/store-night) and MUM (37.9) stay near control breakeven (37.1); pilot a ₹35 night fee (+₹1.83 L/8 wk upside at −5% volume).
