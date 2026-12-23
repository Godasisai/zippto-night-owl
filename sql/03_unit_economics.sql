-- Zippto Night Owl: Unit Economics by Hour Band, City, and Store-Night
-- Formula (per cost_sheet.json):
--   Net Revenue = 0.22 * (GMV - Discount) + Delivery Fee
--   Contribution Margin = Net Revenue - Rider Cost - Packaging (INR 7) - Night Store Cost (INR 2,300/store-night)

-- 1. Contribution Margin by Hour Band (post-launch delivered orders)
WITH store_cost_total AS (
    SELECT SUM(store_night_cost) AS total_night_store_cost FROM store_nights
)
SELECT
    d.hour_band,
    COUNT(*) AS orders,
    ROUND(AVG(d.gmv), 2) AS avg_gmv,
    ROUND(AVG(d.discount), 2) AS avg_discount,
    ROUND(AVG(d.delivery_fee), 2) AS avg_delivery_fee,
    ROUND(AVG(d.net_revenue), 2) AS avg_net_rev,
    ROUND(AVG(d.rider_cost_per_order), 2) AS avg_rider_cost,
    ROUND(AVG(d.packaging_cost), 2) AS avg_packaging,
    ROUND(
        CASE WHEN d.hour_band = 'Night (00-04)'
             THEN (SELECT total_night_store_cost FROM store_cost_total) / COUNT(*)
             ELSE 0.0 END,
        2
    ) AS avg_store_cost,
    ROUND(
        (SUM(d.net_revenue) - SUM(d.rider_cost_per_order) - SUM(d.packaging_cost)
         - CASE WHEN d.hour_band = 'Night (00-04)' THEN (SELECT total_night_store_cost FROM store_cost_total) ELSE 0.0 END)
        / COUNT(*),
        2
    ) AS cm_per_order_inr
FROM clean_delivered_orders d
WHERE d.is_post_launch = 1
GROUP BY d.hour_band
ORDER BY cm_per_order_inr DESC;

-- 2. Contribution Margin by City x Night/Day (post-launch, incl. empty store-nights)
WITH ord AS (
    SELECT
        city,
        is_night,
        COUNT(*) AS orders,
        SUM(gmv) AS gmv,
        SUM(discount) AS discount,
        SUM(delivery_fee) AS delivery_fee,
        SUM(net_revenue) AS net_revenue,
        SUM(rider_cost_per_order) AS rider_cost,
        SUM(packaging_cost) AS packaging_cost
    FROM clean_delivered_orders
    WHERE is_post_launch = 1
    GROUP BY city, is_night
),
sn AS (
    SELECT city, SUM(store_night_cost) AS store_cost, SUM(is_empty) AS empty_nights
    FROM store_nights
    GROUP BY city
)
SELECT
    o.city,
    CASE WHEN o.is_night = 1 THEN 'Night' ELSE 'Day' END AS period,
    o.orders,
    ROUND(o.gmv / o.orders, 2) AS aov_gmv,
    ROUND(o.net_revenue / o.orders, 2) AS net_rev_per_order,
    ROUND(o.rider_cost / o.orders, 2) AS rider_per_order,
    ROUND(o.packaging_cost / o.orders, 2) AS pkg_per_order,
    ROUND(CASE WHEN o.is_night = 1 THEN s.store_cost / o.orders ELSE 0 END, 2) AS store_per_order,
    ROUND(
        (o.net_revenue - o.rider_cost - o.packaging_cost
         - CASE WHEN o.is_night = 1 THEN s.store_cost ELSE 0 END) / o.orders,
        2
    ) AS cm_per_order_inr
FROM ord o
JOIN sn s ON o.city = s.city
ORDER BY o.is_night DESC, cm_per_order_inr ASC;

-- 3. Store-level Night Economics & Breakeven Orders per Store-Night
SELECT
    sn.city,
    sn.store_id,
    COUNT(*) AS total_nights,
    SUM(sn.is_empty) AS empty_nights,
    SUM(sn.night_orders) AS total_night_orders,
    ROUND(1.0 * SUM(sn.night_orders) / COUNT(*), 2) AS orders_per_night,
    ROUND(
        (SUM(0.22 * (sn.gmv - sn.discount) + sn.delivery_fee)
         - SUM(sn.rider_cost) - 7.0 * SUM(sn.night_orders) - SUM(sn.store_night_cost))
        / NULLIF(SUM(sn.night_orders), 0),
        2
    ) AS cm_per_night_order_inr
FROM store_nights sn
GROUP BY sn.city, sn.store_id
ORDER BY cm_per_night_order_inr ASC;
