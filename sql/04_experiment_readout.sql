-- Zippto Night Owl: Experiment Readout SQL (Free Delivery vs Control)

-- 1. Randomisation & Sample Ratio Check (total assigned users)
SELECT
    experiment_group,
    COUNT(*) AS assigned_users,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct
FROM experiment_assignment
GROUP BY experiment_group;

-- 2. User-level Night Outcomes Since Launch (Conversion, Frequency, AOV, Margin before store cost)
WITH user_night AS (
    SELECT
        e.customer_id,
        e.experiment_group,
        COALESCE(COUNT(d.order_id), 0) AS night_orders,
        COALESCE(SUM(d.gmv), 0) AS night_gmv,
        COALESCE(SUM(d.delivery_fee), 0) AS night_delivery_fee,
        COALESCE(SUM(d.net_revenue), 0) AS night_net_rev,
        COALESCE(SUM(d.cm_before_store), 0) AS night_cm_before_store
    FROM experiment_assignment e
    LEFT JOIN clean_delivered_orders d
        ON e.customer_id = d.customer_id
        AND d.is_post_launch = 1
        AND d.is_night = 1
    GROUP BY e.customer_id, e.experiment_group
)
SELECT
    experiment_group,
    COUNT(*) AS assigned_users,
    SUM(CASE WHEN night_orders > 0 THEN 1 ELSE 0 END) AS converting_users,
    ROUND(100.0 * SUM(CASE WHEN night_orders > 0 THEN 1 ELSE 0 END) / COUNT(*), 3) AS conversion_pct,
    SUM(night_orders) AS total_night_orders,
    ROUND(1.0 * SUM(night_orders) / COUNT(*), 4) AS orders_per_assigned_user,
    ROUND(1.0 * SUM(night_orders) / NULLIF(SUM(CASE WHEN night_orders > 0 THEN 1 ELSE 0 END), 0), 3) AS orders_per_converter,
    ROUND(SUM(night_gmv) / NULLIF(SUM(night_orders), 0), 2) AS aov_gmv,
    ROUND(SUM(night_cm_before_store) / NULLIF(SUM(night_orders), 0), 2) AS cm_before_store_per_order,
    ROUND(SUM(night_cm_before_store) / COUNT(*), 2) AS cm_before_store_per_user
FROM user_night
GROUP BY experiment_group;

-- 3. Weekly Novelty Check (Weeks 9 to 16 post-launch)
WITH assigned AS (
    SELECT experiment_group, COUNT(*) AS n_users
    FROM experiment_assignment
    GROUP BY experiment_group
)
SELECT
    d.week_num,
    d.experiment_group,
    COUNT(*) AS night_orders,
    ROUND(1.0 * COUNT(*) / a.n_users, 4) AS orders_per_user,
    ROUND(AVG(d.gmv), 2) AS aov_gmv,
    ROUND(AVG(d.cm_before_store), 2) AS avg_cm_before_store
FROM clean_delivered_orders d
JOIN assigned a USING (experiment_group)
WHERE d.is_post_launch = 1 AND d.is_night = 1
GROUP BY d.week_num, d.experiment_group
ORDER BY d.week_num, d.experiment_group;
