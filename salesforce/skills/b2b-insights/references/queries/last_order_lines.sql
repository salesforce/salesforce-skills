-- AH-8 items of the profiled account's last order, from account_orders, one row per product.
-- last_order_predicate names that one order's qualified identity over alias l. scan_start_timestamp
-- is the start of the last order's day and end_timestamp the day after the as-of, so the scan stays small.
WITH lines AS (
  {{order_lines_cte_body}}
), products AS (
  SELECT l.product_id, l.product_key, COUNT(*) AS line_count,
    CASE WHEN COUNT(l.units) = COUNT(*) THEN SUM(l.units) ELSE NULL END AS units,
    CASE WHEN COUNT(l.line_amount) = COUNT(*) THEN SUM(l.line_amount) ELSE NULL END AS sales
  FROM lines l
  WHERE ({{last_order_predicate}})
  GROUP BY l.product_id, l.product_key
)
SELECT s.product_id, s.product_key, s.line_count, s.units, s.sales, p."ssot__Name__c" AS product_name
FROM products s
LEFT JOIN "ssot__GoodsProduct__dlm" p ON {{sales_product_identity_predicate}}
ORDER BY s.sales DESC NULLS LAST, LOWER(p."ssot__Name__c") ASC NULLS LAST, s.product_id, s.product_key
