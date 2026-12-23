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


---

# Technical Report Appendix

## M1: Data Quality Audit

| Stage / Issue | Rows Affected | Fix |
|---|---:|---|
| Raw `orders.csv` | 340,249 | Preserved raw IDs & timestamps |
| Duplicate `order_id` rows | 3,702 (1,133 exact + 2,569 cross-system) | Normalized city + UTC→IST, deduplicated on `order_id` |
| UTC vs IST timestamps | 102,224 `legacy_pos` rows ending in `'Z'` | Converted UTC→IST (+05:30); avoided **17,710** night/day flips (7,504 false night, 10,206 missed) |
| City spelling variants | 102,359 rows (13 variants → 4 cities) | Mapped case-insensitively with whitespace trimmed |
| QA test orders | 917 raw (900 unique, `C_TEST_QA`, GMV=₹1) | Removed all `is_test = True` (cleared all 171 `discount > gmv` rows) |
| Refunds (`-R` rows) | 10,005 negative rows (stamped +6h) | Linked 100% to parent `order_id` (0 unmatched) |
| Cancelled orders | 8,661 non-test cancelled rows | Excluded from delivered KPIs |
| Final clean delivered | **316,981** | 143,255 pre-launch + 173,726 post-launch (29,343 night, 144,383 day) |

## M2: Unit Economics Summary
- **Store-night grid:** 16 night-enabled stores × 56 nights = **896 store-nights** (0 empty), total fixed cost = **₹20,60,800**.
- **Night P&L / order:** Net Rev ₹113.71 − Rider ₹58.00 − Packaging ₹7.00 = **+₹48.71 pre-store CM** − ₹70.23 store cost = **−₹21.52/order**.
- **Day P&L / order:** Net Rev ₹138.99 − Rider ₹34.81 − Packaging ₹7.00 = **+₹97.17/order**.
- **City breakdown (night):** Hyderabad −₹52.14, Gurugram −₹50.65, Mumbai −₹9.41, Bengaluru −₹1.77.

## M3: The 12 Business Questions & SQL Queries

### Q1: Total delivered orders after cleaning (all 16 weeks)

```text
 delivered_orders_all_16_weeks
                        316981
```

```sql
SELECT
    COUNT(*) AS delivered_orders_all_16_weeks
FROM clean_delivered_orders
```

### Q2: Net GMV (GMV minus refunds) by city since launch, ranked

```text
 city_rank      city  delivered_orders  gross_gmv_inr  refunded_gmv_inr  net_gmv_inr
         1 Bengaluru             58749    32768928.70         645156.96  32123771.74
         2    Mumbai             53326    29750190.00         586162.51  29164027.49
         3  Gurugram             31009    17351666.92         334294.26  17017372.66
         4 Hyderabad             30642    17133019.82         317167.30  16815852.52
```

```sql
SELECT
    RANK() OVER (ORDER BY SUM(net_gmv) DESC) AS city_rank,
    city,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gmv), 2) AS gross_gmv_inr,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv_inr,
    ROUND(SUM(net_gmv), 2) AS net_gmv_inr
FROM clean_delivered_orders
WHERE is_post_launch = 1
GROUP BY city
ORDER BY net_gmv_inr DESC
```

### Q3: Share of orders since launch that are night orders (%)

```text
 total_orders_since_launch  night_orders  day_orders  night_order_share_pct
                    173726         29343      144383                  16.89
```

```sql
SELECT
    COUNT(*) AS total_orders_since_launch,
    SUM(is_night) AS night_orders,
    SUM(1 - is_night) AS day_orders,
    ROUND(100.0 * SUM(is_night) / COUNT(*), 2) AS night_order_share_pct
FROM clean_delivered_orders
WHERE is_post_launch = 1
```

### Q4: Average order value (GMV) of night and day orders since launch

```text
                 period  orders  aov_gmv_inr  aov_net_gmv_inr
Night (00:00-04:00 IST)   29343       475.08           462.16
  Day (04:00-24:00 IST)  144383       575.30           564.89
```

```sql
SELECT
    CASE WHEN is_night = 1 THEN 'Night (00:00-04:00 IST)' ELSE 'Day (04:00-24:00 IST)' END AS period,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS aov_gmv_inr,
    ROUND(AVG(net_gmv), 2) AS aov_net_gmv_inr
FROM clean_delivered_orders
WHERE is_post_launch = 1
GROUP BY is_night
ORDER BY is_night DESC
```

### Q5: On-time % (delivered <= promised minutes) for night and day orders since launch

```text
                 period  orders  on_time_orders  on_time_pct  avg_promised_min  avg_delivered_min
Night (00:00-04:00 IST)   29343           23566        80.31              15.0              12.51
  Day (04:00-24:00 IST)  144383           96136        66.58              10.0               9.12
```

```sql
SELECT
    CASE WHEN is_night = 1 THEN 'Night (00:00-04:00 IST)' ELSE 'Day (04:00-24:00 IST)' END AS period,
    COUNT(*) AS orders,
    SUM(on_time) AS on_time_orders,
    ROUND(100.0 * SUM(on_time) / COUNT(*), 2) AS on_time_pct,
    ROUND(AVG(promised_minutes), 2) AS avg_promised_min,
    ROUND(AVG(delivered_minutes), 2) AS avg_delivered_min
FROM clean_delivered_orders
WHERE is_post_launch = 1
GROUP BY is_night
ORDER BY is_night DESC
```

### Q6: Contribution margin per order for night and day orders since launch (including empty store-nights)

```text
                 period  orders  net_rev_per_order  rider_cost_per_order  packaging_per_order  night_store_cost_per_order  cm_per_order_inr  total_cm_inr  cm_per_order_refund_adj_22pct_inr
Night (00:00-04:00 IST)   29343             113.71                 58.00                  7.0                       70.23            -21.52    -631513.43                             -24.36
  Day (04:00-24:00 IST)  144383             138.99                 34.81                  7.0                        0.00             97.17   14030313.76                              94.88
```

```sql
WITH order_agg AS (
    SELECT
        is_night,
        COUNT(*) AS orders,
        SUM(gmv) AS total_gmv,
        SUM(discount) AS total_discount,
        SUM(delivery_fee) AS total_delivery_fee,
        SUM(net_revenue) AS total_net_revenue,
        SUM(rider_cost_per_order) AS total_rider_cost,
        SUM(packaging_cost) AS total_packaging_cost,
        SUM(refund_amount) AS total_refund_amount
    FROM clean_delivered_orders
    WHERE is_post_launch = 1
    GROUP BY is_night
),
store_cost AS (
    SELECT
        1 AS is_night,
        COUNT(*) AS total_store_nights,
        SUM(is_empty) AS empty_store_nights,
        SUM(store_night_cost) AS total_night_store_cost
    FROM store_nights
)
SELECT
    CASE WHEN o.is_night = 1 THEN 'Night (00:00-04:00 IST)' ELSE 'Day (04:00-24:00 IST)' END AS period,
    o.orders,
    ROUND(o.total_net_revenue / o.orders, 2) AS net_rev_per_order,
    ROUND(o.total_rider_cost / o.orders, 2) AS rider_cost_per_order,
    ROUND(o.total_packaging_cost / o.orders, 2) AS packaging_per_order,
    ROUND(COALESCE(s.total_night_store_cost, 0) / o.orders, 2) AS night_store_cost_per_order,
    ROUND(
        (o.total_net_revenue - o.total_rider_cost - o.total_packaging_cost - COALESCE(s.total_night_store_cost, 0)) / o.orders,
        2
    ) AS cm_per_order_inr,
    ROUND(
        o.total_net_revenue - o.total_rider_cost - o.total_packaging_cost - COALESCE(s.total_night_store_cost, 0),
        2
    ) AS total_cm_inr,
    ROUND(
        (o.total_net_revenue - 0.22 * o.total_refund_amount - o.total_rider_cost - o.total_packaging_cost - COALESCE(s.total_night_store_cost, 0)) / o.orders,
        2
    ) AS cm_per_order_refund_adj_22pct_inr
FROM order_agg o
LEFT JOIN store_cost s ON o.is_night = s.is_night
ORDER BY o.is_night DESC
```

### Q7: City with the most negative contribution margin per night order

```text
     city  night_orders  store_nights  empty_store_nights  net_rev_per_order  rider_cost_per_order  packaging_per_order  store_cost_per_order  cm_per_night_order_inr  total_night_cm_inr
Hyderabad          5061           224                   0             114.65                  58.0                  7.0                101.80                  -52.14          -263896.17
 Gurugram          5239           224                   0             112.68                  58.0                  7.0                 98.34                  -50.65          -265379.95
   Mumbai          8973           224                   0             113.01                  58.0                  7.0                 57.42                   -9.41           -84421.58
Bengaluru         10070           224                   0             114.39                  58.0                  7.0                 51.16                   -1.77           -17815.72
```

```sql
WITH city_orders AS (
    SELECT
        city,
        COUNT(*) AS night_orders,
        SUM(net_revenue) AS total_net_revenue,
        SUM(rider_cost_per_order) AS total_rider_cost,
        SUM(packaging_cost) AS total_packaging_cost
    FROM clean_delivered_orders
    WHERE is_post_launch = 1 AND is_night = 1
    GROUP BY city
),
city_store_cost AS (
    SELECT
        city,
        COUNT(*) AS store_nights,
        SUM(is_empty) AS empty_store_nights,
        SUM(store_night_cost) AS total_night_store_cost
    FROM store_nights
    GROUP BY city
)
SELECT
    c.city,
    c.night_orders,
    s.store_nights,
    s.empty_store_nights,
    ROUND(c.total_net_revenue / c.night_orders, 2) AS net_rev_per_order,
    ROUND(c.total_rider_cost / c.night_orders, 2) AS rider_cost_per_order,
    ROUND(c.total_packaging_cost / c.night_orders, 2) AS packaging_per_order,
    ROUND(s.total_night_store_cost / c.night_orders, 2) AS store_cost_per_order,
    ROUND(
        (c.total_net_revenue - c.total_rider_cost - c.total_packaging_cost - s.total_night_store_cost) / c.night_orders,
        2
    ) AS cm_per_night_order_inr,
    ROUND(
        c.total_net_revenue - c.total_rider_cost - c.total_packaging_cost - s.total_night_store_cost,
        2
    ) AS total_night_cm_inr
FROM city_orders c
JOIN city_store_cost s ON c.city = s.city
ORDER BY cm_per_night_order_inr ASC
```

### Q8: Night repeat rate (% of customers with >=1 night order since launch who placed >=2)

```text
 unique_night_customers  repeat_night_customers  night_repeat_rate_pct
                   8968                    7687                  85.72
```

```sql
WITH cust_night AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM clean_delivered_orders
    WHERE is_post_launch = 1 AND is_night = 1
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS unique_night_customers,
    SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) AS repeat_night_customers,
    ROUND(100.0 * SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_repeat_rate_pct
FROM cust_night
```

### Q9: Refund rate (refunded GMV as % of GMV) for night and day orders since launch

```text
                 period  orders  refunded_orders  refund_order_rate_pct  gross_gmv_inr  refunded_gmv_inr  refund_gmv_rate_pct
Night (00:00-04:00 IST)   29343             1357                   4.62    13940154.26         378998.28                 2.72
  Day (04:00-24:00 IST)  144383             4320                   2.99    83063651.18        1503782.75                 1.81
```

```sql
SELECT
    CASE WHEN is_night = 1 THEN 'Night (00:00-04:00 IST)' ELSE 'Day (04:00-24:00 IST)' END AS period,
    COUNT(*) AS orders,
    SUM(has_refund) AS refunded_orders,
    ROUND(100.0 * SUM(has_refund) / COUNT(*), 2) AS refund_order_rate_pct,
    ROUND(SUM(gmv), 2) AS gross_gmv_inr,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv_inr,
    ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_gmv_rate_pct
FROM clean_delivered_orders
WHERE is_post_launch = 1
GROUP BY is_night
ORDER BY is_night DESC
```

### Q10: Duplicate order rows removed

```text
 duplicate_order_rows_removed  raw_rows  distinct_order_ids
                         3702    340249              336547
```

```sql
SELECT
    COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_order_rows_removed,
    COUNT(*) AS raw_rows,
    COUNT(DISTINCT order_id) AS distinct_order_ids
FROM raw_orders
```

### Q11: Raw rows with timestamps stamped in UTC

```text
 raw_utc_rows  rows_ending_with_z
       102224              102224
```

```sql
SELECT
    COUNT(*) AS raw_utc_rows,
    SUM(CASE WHEN created_at LIKE '%Z' THEN 1 ELSE 0 END) AS rows_ending_with_z
FROM raw_orders
WHERE source_system = 'legacy_pos'
```

### Q12: Experiment - night orders per assigned user (free_delivery vs control) since launch & % lift

```text
experiment_group  assigned_users  night_orders  converting_users  night_orders_per_user  night_conversion_pct  pct_lift_vs_control
   free_delivery           21098         15754              4542                 0.7467                 21.53                14.85
         control           20902         13589              4426                 0.6501                 21.18                 0.00
```

```sql
WITH assigned AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users
    FROM experiment_assignment
    GROUP BY experiment_group
),
night_orders AS (
    SELECT
        experiment_group,
        COUNT(*) AS night_orders,
        COUNT(DISTINCT customer_id) AS converting_users
    FROM clean_delivered_orders
    WHERE is_post_launch = 1 AND is_night = 1
    GROUP BY experiment_group
)
SELECT
    a.experiment_group,
    a.assigned_users,
    n.night_orders,
    n.converting_users,
    ROUND(1.0 * n.night_orders / a.assigned_users, 4) AS night_orders_per_user,
    ROUND(100.0 * n.converting_users / a.assigned_users, 2) AS night_conversion_pct,
    ROUND(
        100.0 * (
            (1.0 * n.night_orders / a.assigned_users)
            / (SELECT 1.0 * n2.night_orders / a2.assigned_users
               FROM assigned a2 JOIN night_orders n2 USING (experiment_group)
               WHERE a2.experiment_group = 'control')
            - 1.0
        ),
        2
    ) AS pct_lift_vs_control
FROM assigned a
JOIN night_orders n USING (experiment_group)
ORDER BY a.experiment_group DESC
```

## M4: Experiment Readout Highlights
- **SRM:** 21,098 vs 20,902 (`χ² = 0.9147`, `p = 0.3389`) — PASS.
- **Pooled Night Orders/User:** `0.7467` vs `0.6501` (`+14.86%`, `p = 1.66e-10`).
- **Novelty decay slope:** `-4.258 pp/week` (`R² = 0.815`, `p = 0.0022`) — **Week 16 lift = −0.03% (`p = 0.994`)**.
- **Incremental CM before store cost:** ₹-263,247.90 across 2,037.6 incremental orders = **₹-129.20 per incremental order**.

## Bonus Analyses
1. **Daytime Halo:** Naive diff `+0.0018` (`p=0.960`), DiD `-0.0530` (`p=0.089`), ITT `+0.0326` (`p=0.275`) — no halo effect.
2. **4-Week Demand Forecast (W17–W20):** **13,433 orders** (479.8/day), backtest MAPE **4.61%**.
3. **Ask the Data Chat:** Live, zero-API-key interactive chat tab inside `app/app.py`.

## M7: AI Judgment
1. **Where AI helped:** Fast profiling of 340,249 rows, vectorized cleaning pipeline, SQL CTE generation, statistical testing (Welch t, z-test, SRM, Mann-Whitney U, OLS forecast), Streamlit UI, and PDF generation.
2. **How we verified:** Re-ran all 12 questions in pure SQL against `data/zippto.db`; enforced hard assertions on unmapped cities, unmatched refunds, FK orphans, and exact funnel reconciliation.
3. **Where AI was wrong:**
   - Naive `df.drop_duplicates()` found only **1,133** exact duplicates, missing **2,569** cross-system (`app` vs `legacy_pos`) duplicate `order_id`s (true count: **3,702**).
   - First audit log counted cancelled orders before removing test rows (`8,691` vs true `8,661`, a 30-row funnel mismatch).
   - Refund rows are stamped exactly `+6 hours` after parent orders — bucketing by refund timestamp shifts night refunds into hours 04:00–05:00! Fixed via parent `order_id` join.
