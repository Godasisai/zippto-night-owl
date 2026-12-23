-- Q1: Total delivered orders after cleaning (all 16 weeks)
SELECT
    COUNT(*) AS delivered_orders_all_16_weeks
FROM clean_delivered_orders;

-- Q2: Net GMV (GMV minus refunds) by city since launch, ranked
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
ORDER BY net_gmv_inr DESC;

-- Q3: Share of orders since launch that are night orders (%)
SELECT
    COUNT(*) AS total_orders_since_launch,
    SUM(is_night) AS night_orders,
    SUM(1 - is_night) AS day_orders,
    ROUND(100.0 * SUM(is_night) / COUNT(*), 2) AS night_order_share_pct
FROM clean_delivered_orders
WHERE is_post_launch = 1;

-- Q4: Average order value (GMV) of night and day orders since launch
SELECT
    CASE WHEN is_night = 1 THEN 'Night (00:00-04:00 IST)' ELSE 'Day (04:00-24:00 IST)' END AS period,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS aov_gmv_inr,
    ROUND(AVG(net_gmv), 2) AS aov_net_gmv_inr
FROM clean_delivered_orders
WHERE is_post_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;

-- Q5: On-time % (delivered <= promised minutes) for night and day orders since launch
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
ORDER BY is_night DESC;

-- Q6: Contribution margin per order for night and day orders since launch (including empty store-nights)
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
ORDER BY o.is_night DESC;

-- Q7: City with the most negative contribution margin per night order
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
ORDER BY cm_per_night_order_inr ASC;

-- Q8: Night repeat rate (% of customers with >=1 night order since launch who placed >=2)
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
FROM cust_night;

-- Q9: Refund rate (refunded GMV as % of GMV) for night and day orders since launch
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
ORDER BY is_night DESC;

-- Q10: Duplicate order rows removed
SELECT
    COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_order_rows_removed,
    COUNT(*) AS raw_rows,
    COUNT(DISTINCT order_id) AS distinct_order_ids
FROM raw_orders;

-- Q11: Raw rows with timestamps stamped in UTC
SELECT
    COUNT(*) AS raw_utc_rows,
    SUM(CASE WHEN created_at LIKE '%Z' THEN 1 ELSE 0 END) AS rows_ending_with_z
FROM raw_orders
WHERE source_system = 'legacy_pos';

-- Q12: Experiment - night orders per assigned user (free_delivery vs control) since launch & % lift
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
ORDER BY a.experiment_group DESC;
