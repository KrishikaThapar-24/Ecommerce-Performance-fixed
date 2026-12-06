-- Row counts
SELECT 'orders' table_name, COUNT(*) row_count FROM raw.orders
UNION ALL SELECT 'items', COUNT(*) FROM raw.order_items
UNION ALL SELECT 'payments', COUNT(*) FROM raw.order_payments
UNION ALL SELECT 'reviews', COUNT(*) FROM raw.order_reviews;

-- Duplicate natural keys (run BEFORE 02_constraints_indexes.sql; all should return 0 rows)
SELECT order_id, order_item_id, COUNT(*) FROM raw.order_items GROUP BY 1,2 HAVING COUNT(*)>1;
SELECT order_id, COUNT(*) FROM raw.orders GROUP BY 1 HAVING COUNT(*)>1;
SELECT customer_id, COUNT(*) FROM raw.customers GROUP BY 1 HAVING COUNT(*)>1;
SELECT product_id, COUNT(*) FROM raw.products GROUP BY 1 HAVING COUNT(*)>1;
SELECT seller_id, COUNT(*) FROM raw.sellers GROUP BY 1 HAVING COUNT(*)>1;

-- Orphan checks (all should be 0)
SELECT COUNT(*) AS orphan_item_orders FROM raw.order_items i LEFT JOIN raw.orders o USING(order_id) WHERE o.order_id IS NULL;
SELECT COUNT(*) AS orphan_items_products FROM raw.order_items i LEFT JOIN raw.products p USING(product_id) WHERE p.product_id IS NULL;
SELECT COUNT(*) AS orphan_items_sellers FROM raw.order_items i LEFT JOIN raw.sellers s USING(seller_id) WHERE s.seller_id IS NULL;
SELECT COUNT(*) AS orphan_orders_customers FROM raw.orders o LEFT JOIN raw.customers c USING(customer_id) WHERE c.customer_id IS NULL;

-- Reconciliation: eligible item GMS from raw tables must equal every mart view (diff = 0 means PASS)
WITH raw_total AS (
  SELECT SUM(i.price) AS gms FROM raw.order_items i JOIN mart.v_eligible_orders o USING(order_id)
)
SELECT 'monthly' AS view_name, (SELECT SUM(gms_brl) FROM mart.v_monthly_kpis) AS view_gms, r.gms AS raw_gms,
       ROUND((SELECT SUM(gms_brl) FROM mart.v_monthly_kpis) - r.gms, 2) AS diff FROM raw_total r
UNION ALL SELECT 'category', (SELECT SUM(gms_brl) FROM mart.v_category_kpis), r.gms,
       ROUND((SELECT SUM(gms_brl) FROM mart.v_category_kpis) - r.gms, 2) FROM raw_total r
UNION ALL SELECT 'seller', (SELECT SUM(gms_brl) FROM mart.v_seller_gms), r.gms,
       ROUND((SELECT SUM(gms_brl) FROM mart.v_seller_gms) - r.gms, 2) FROM raw_total r
UNION ALL SELECT 'fact_order_items', (SELECT SUM(gms_brl) FROM dw.fact_order_items), r.gms,
       ROUND((SELECT SUM(gms_brl) FROM dw.fact_order_items) - r.gms, 2) FROM raw_total r;

-- Eligible order count must match the monthly view
SELECT (SELECT COUNT(*) FROM mart.v_eligible_orders) AS eligible_orders,
       (SELECT SUM(orders) FROM mart.v_monthly_kpis) AS reported_orders;
