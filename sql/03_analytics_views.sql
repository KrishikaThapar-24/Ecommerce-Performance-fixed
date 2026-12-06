-- Analysis window and eligibility match config/targets.json:
--   complete months 2017-01 .. 2018-08; statuses delivered/shipped/invoiced/processing/approved.
CREATE OR REPLACE VIEW mart.v_eligible_orders AS
SELECT o.* FROM raw.orders o
WHERE o.order_status IN ('delivered','shipped','invoiced','processing','approved')
  AND o.order_purchase_timestamp >= '2017-01-01' AND o.order_purchase_timestamp < '2018-09-01';

CREATE OR REPLACE VIEW mart.v_order_kpis AS
WITH item_gms AS (
 SELECT order_id, SUM(price) AS gms_brl, COUNT(*) AS item_count
 FROM raw.order_items GROUP BY order_id
),
review_by_order AS (
 SELECT order_id, AVG(review_score::numeric) AS review_score
 FROM raw.order_reviews GROUP BY order_id
)
SELECT o.order_id, o.order_purchase_timestamp,
       DATE_TRUNC('month',o.order_purchase_timestamp)::date AS order_month,
       o.order_status, c.customer_state,
       COALESCE(i.gms_brl,0) AS gms_brl, COALESCE(i.item_count,0) AS item_count,
       r.review_score,
       (o.order_status='delivered' AND o.order_delivered_customer_date IS NOT NULL
         AND o.order_estimated_delivery_date IS NOT NULL) AS is_delivered,
       (o.order_status='delivered' AND o.order_delivered_customer_date IS NOT NULL
         AND o.order_estimated_delivery_date IS NOT NULL
         AND o.order_delivered_customer_date > o.order_estimated_delivery_date) AS is_late
FROM mart.v_eligible_orders o
LEFT JOIN raw.customers c ON c.customer_id=o.customer_id
LEFT JOIN item_gms i ON i.order_id=o.order_id
LEFT JOIN review_by_order r ON r.order_id=o.order_id;

CREATE OR REPLACE VIEW mart.v_monthly_kpis AS
SELECT order_month,
       SUM(gms_brl) AS gms_brl,
       COUNT(DISTINCT order_id) AS orders,
       SUM(gms_brl)/NULLIF(COUNT(DISTINCT order_id),0) AS aov_brl,
       AVG(review_score) AS avg_review_score,
       COUNT(*) FILTER (WHERE is_delivered) AS delivered_orders,
       COUNT(*) FILTER (WHERE is_late) AS late_orders,
       COUNT(*) FILTER (WHERE is_late)::numeric / NULLIF(COUNT(*) FILTER (WHERE is_delivered),0) AS late_delivery_rate
FROM mart.v_order_kpis
GROUP BY order_month;

CREATE OR REPLACE VIEW mart.v_category_kpis AS
SELECT COALESCE(t.product_category_name_english,p.product_category_name,'unknown') AS category,
       SUM(i.price) AS gms_brl, COUNT(*) AS item_count,
       COUNT(DISTINCT i.seller_id) AS seller_count
FROM raw.order_items i
JOIN mart.v_eligible_orders o ON o.order_id=i.order_id
LEFT JOIN raw.products p ON p.product_id=i.product_id
LEFT JOIN raw.category_translation t ON t.product_category_name=p.product_category_name
GROUP BY 1;

CREATE OR REPLACE VIEW mart.v_seller_gms AS
SELECT i.seller_id, s.seller_state, SUM(i.price) AS gms_brl, COUNT(*) AS item_count,
       COUNT(DISTINCT DATE_TRUNC('month',o.order_purchase_timestamp)) AS months_active,
       SUM(i.price)/COUNT(DISTINCT DATE_TRUNC('month',o.order_purchase_timestamp)) AS avg_monthly_gms_brl
FROM raw.order_items i
JOIN mart.v_eligible_orders o ON o.order_id=i.order_id
LEFT JOIN raw.sellers s ON s.seller_id=i.seller_id
GROUP BY i.seller_id,s.seller_state;

-- Business question 3: delivery performance vs review score
CREATE OR REPLACE VIEW mart.v_delivery_vs_reviews AS
SELECT CASE WHEN d <= 0 THEN '1 On time / early' WHEN d <= 3 THEN '2 1-3 days late'
            WHEN d <= 7 THEN '3 4-7 days late' ELSE '4 8+ days late' END AS delivery_bucket,
       COUNT(*) AS orders, AVG(review_score) AS avg_review_score,
       AVG((review_score<=2)::int) AS pct_1_2_star
FROM (
  SELECT k.review_score,
         EXTRACT(EPOCH FROM (o.order_delivered_customer_date - o.order_estimated_delivery_date))/86400 AS d
  FROM mart.v_order_kpis k JOIN raw.orders o USING(order_id)
  WHERE k.is_delivered AND k.review_score IS NOT NULL
) x GROUP BY 1 ORDER BY 1;
