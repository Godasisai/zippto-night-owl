-- Zippto Night Owl: Data Cleaning Pipeline (SQL Reference)
-- This script documents the exact SQL transformations corresponding to scripts/build_pipeline.py.
-- Input: raw_orders (340,249 rows) + customers, stores, riders, experiment_assignment, cost tables.

-- Step 1: Normalize city names and UTC->IST timestamps, and rank duplicates deterministically
WITH normalized AS (
    SELECT
        order_id,
        customer_id,
        store_id,
        rider_id,
        city AS city_raw,
        CASE LOWER(TRIM(city))
            WHEN 'bengaluru' THEN 'Bengaluru'
            WHEN 'bangalore' THEN 'Bengaluru'
            WHEN 'blr'       THEN 'Bengaluru'
            WHEN 'mumbai'    THEN 'Mumbai'
            WHEN 'bombay'    THEN 'Mumbai'
            WHEN 'gurugram'  THEN 'Gurugram'
            WHEN 'gurgaon'   THEN 'Gurugram'
            WHEN 'hyderabad' THEN 'Hyderabad'
            WHEN 'hyd'       THEN 'Hyderabad'
            ELSE TRIM(city)
        END AS city,
        source_system,
        created_at AS created_at_raw,
        CASE
            WHEN source_system = 'legacy_pos' OR created_at LIKE '%Z'
                THEN datetime(replace(replace(created_at, 'T', ' '), 'Z', ''), '+5 hours', '+30 minutes')
            ELSE datetime(created_at)
        END AS created_at_ist,
        status,
        gmv,
        discount,
        delivery_fee,
        COALESCE(promo_code, 'NONE') AS promo_code,
        promised_minutes,
        delivered_minutes,
        is_test,
        ROW_NUMBER() OVER (
            PARTITION BY order_id
            ORDER BY CASE WHEN source_system = 'app' THEN 0 ELSE 1 END
        ) AS rn
    FROM raw_orders
),
-- Step 2: Deduplicate on order_id (removes 3,702 rows: 1,133 exact + 2,569 cross-system normalized)
deduped AS (
    SELECT *
    FROM normalized
    WHERE rn = 1
),
-- Step 3: Remove internal QA test orders (is_test = 1 / customer_id = 'C_TEST_QA')
real_orders AS (
    SELECT *
    FROM deduped
    WHERE is_test = 0
),
-- Step 4: Aggregate refund rows (separate negative rows linked via base order_id without '-R')
refunds AS (
    SELECT
        REPLACE(order_id, '-R', '') AS base_order_id,
        SUM(ABS(gmv)) AS refund_amount,
        COUNT(*) AS refund_count,
        MAX(created_at_ist) AS refunded_at_ist
    FROM real_orders
    WHERE status = 'REFUNDED'
    GROUP BY REPLACE(order_id, '-R', '')
)
-- Step 5: Join refunds back onto base orders (1:1 grain, zero double counting)
SELECT
    o.order_id,
    o.customer_id,
    o.store_id,
    o.rider_id,
    o.city,
    o.created_at_ist,
    CAST(strftime('%H', o.created_at_ist) AS INTEGER) AS hour_ist,
    CASE WHEN CAST(strftime('%H', o.created_at_ist) AS INTEGER) BETWEEN 0 AND 3 THEN 1 ELSE 0 END AS is_night,
    CASE WHEN o.created_at_ist >= '2026-09-28 00:00:00' THEN 1 ELSE 0 END AS is_post_launch,
    o.status,
    o.gmv,
    COALESCE(r.refund_amount, 0.0) AS refund_amount,
    o.gmv - COALESCE(r.refund_amount, 0.0) AS net_gmv,
    o.discount,
    o.delivery_fee,
    o.promo_code,
    o.promised_minutes,
    o.delivered_minutes,
    CASE WHEN o.delivered_minutes <= o.promised_minutes THEN 1 ELSE 0 END AS on_time
FROM real_orders o
LEFT JOIN refunds r ON o.order_id = r.base_order_id
WHERE o.status = 'DELIVERED';
