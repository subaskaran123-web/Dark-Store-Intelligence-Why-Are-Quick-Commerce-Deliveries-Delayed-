-- ===== Q1. Headline KPIs =====
SELECT COUNT(*) AS total_orders,
       ROUND(AVG(delivery_time_min),1) AS avg_delivery_min,
       ROUND(100.0*SUM(is_delayed)/COUNT(*),1) AS delay_rate_pct,
       ROUND(AVG(CASE WHEN is_delayed=1 THEN delay_min END),1) AS avg_delay_when_late_min
FROM orders;

-- ===== Q2. Where does the time go? (delivery time breakdown, on-time vs delayed) =====
SELECT CASE WHEN is_delayed=1 THEN 'Delayed' ELSE 'On-time' END AS status,
       ROUND(AVG(prep_time_min),1)    AS avg_prep,
       ROUND(AVG(partner_wait_min),1) AS avg_partner_wait,
       ROUND(AVG(travel_time_min),1)  AS avg_travel,
       ROUND(AVG(delivery_time_min),1) AS avg_total
FROM orders GROUP BY is_delayed;

-- ===== Q3. Hour-of-day bottlenecks =====
SELECT order_hour, COUNT(*) AS orders,
       ROUND(AVG(prep_time_min),1) AS avg_prep,
       ROUND(AVG(partner_wait_min),1) AS avg_wait,
       ROUND(100.0*SUM(is_delayed)/COUNT(*),1) AS delay_rate_pct
FROM orders GROUP BY order_hour ORDER BY order_hour;

-- ===== Q4. Peak vs off-peak =====
SELECT CASE WHEN is_peak_hour=1 THEN 'Peak' ELSE 'Off-peak' END AS period,
       COUNT(*) AS orders, ROUND(AVG(delivery_time_min),1) AS avg_delivery_min,
       ROUND(100.0*SUM(is_delayed)/COUNT(*),1) AS delay_rate_pct
FROM orders GROUP BY is_peak_hour;

-- ===== Q5. Store-wise fulfilment efficiency (ranked) =====
SELECT RANK() OVER (ORDER BY SUM(o.is_delayed)*1.0/COUNT(*) DESC) AS worst_rank,
       s.store_name, s.pickers_capacity_per_hr AS capacity,
       COUNT(*) AS orders,
       ROUND(AVG(o.prep_time_min),1) AS avg_prep,
       ROUND(AVG(o.delivery_time_min),1) AS avg_delivery,
       ROUND(100.0*SUM(o.is_delayed)/COUNT(*),1) AS delay_rate_pct
FROM orders o JOIN stores s ON s.store_id=o.store_id
GROUP BY s.store_id, s.store_name, s.pickers_capacity_per_hr
ORDER BY worst_rank;

-- ===== Q6. Store x peak hour overload (load ratio > 1 = demand above picking capacity) =====
SELECT s.store_name, o.order_hour,
       COUNT(*) AS orders,
       ROUND(AVG(o.store_load_ratio),2) AS avg_load_ratio,
       ROUND(AVG(o.prep_time_min),1) AS avg_prep
FROM orders o JOIN stores s ON s.store_id=o.store_id
WHERE o.is_peak_hour=1
GROUP BY s.store_name, o.order_hour
HAVING AVG(o.store_load_ratio) > 1.0
ORDER BY avg_prep DESC LIMIT 15;

-- ===== Q7. Delivery partner comparison, peak vs off-peak =====
SELECT p.partner_name,
       CASE WHEN o.is_peak_hour=1 THEN 'Peak' ELSE 'Off-peak' END AS period,
       COUNT(*) AS orders,
       ROUND(AVG(o.partner_wait_min),1) AS avg_wait,
       ROUND(AVG(o.travel_time_min),1)  AS avg_travel,
       ROUND(100.0*SUM(o.is_delayed)/COUNT(*),1) AS delay_rate_pct
FROM orders o JOIN partners p ON p.partner_id=o.partner_id
GROUP BY p.partner_name, o.is_peak_hour
ORDER BY p.partner_name, period;

-- ===== Q8. Most frequently out-of-stock products =====
SELECT pr.product_name, pr.category, COUNT(*) AS oos_orders,
       ROUND(100.0*COUNT(*)/(SELECT COUNT(*) FROM orders WHERE has_oos_item=1),1) AS share_of_oos_pct
FROM orders o JOIN products pr ON pr.product_id=o.oos_product_id
WHERE o.has_oos_item=1
GROUP BY pr.product_id, pr.product_name, pr.category
ORDER BY oos_orders DESC LIMIT 10;

-- ===== Q9. Impact of an out-of-stock item on prep time and delay =====
SELECT has_oos_item, COUNT(*) AS orders,
       ROUND(AVG(prep_time_min),1) AS avg_prep,
       ROUND(100.0*SUM(is_delayed)/COUNT(*),1) AS delay_rate_pct
FROM orders GROUP BY has_oos_item;

-- ===== Q10. Delay by distance band =====
SELECT CASE WHEN distance_km<1 THEN '0-1 km' WHEN distance_km<2 THEN '1-2 km'
            WHEN distance_km<3 THEN '2-3 km' ELSE '3+ km' END AS distance_band,
       COUNT(*) AS orders, ROUND(AVG(delivery_time_min),1) AS avg_delivery,
       ROUND(100.0*SUM(is_delayed)/COUNT(*),1) AS delay_rate_pct
FROM orders GROUP BY 1 ORDER BY MIN(distance_km);

-- ===== Q11. Daily delay trend with 7-day moving average =====
WITH daily AS (
  SELECT order_date, 100.0*SUM(is_delayed)/COUNT(*) AS delay_rate
  FROM orders GROUP BY order_date)
SELECT order_date, ROUND(delay_rate,1) AS delay_rate_pct,
       ROUND(AVG(delay_rate) OVER (ORDER BY order_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW),1) AS delay_7d_avg
FROM daily ORDER BY order_date;
