-- IR-10 unit return rate per product for the orders placed in [scan_start, end): units of the
-- product on return lines of those orders, created before the observation cutoff, over units of
-- it ordered in them. Returns join by order, not by order line, so a returned product missing
-- from its order's lines still counts; it has no baseline when none of it was ordered.
WITH lines AS (
  {{order_lines_cte_body}}
), cohort AS (
  SELECT order_id, order_key FROM lines GROUP BY order_id, order_key
), ordered AS (
  SELECT product_id, product_key, COUNT(*) AS order_lines, COUNT(units) AS quantity_lines,
    SUM(units) AS known_units
  FROM lines GROUP BY product_id, product_key
), returns AS (
  SELECT ro."ssot__Id__c" AS return_id, ro."KQ_Id__c" AS return_key
  FROM "ssot__ReturnOrder__dlm" ro JOIN cohort o ON {{return_order_identity_predicate}}
  WHERE {{return_source_predicate}}
    AND ro."ssot__CreatedDate__c" < {{observation_cutoff_timestamp}}
), returned AS (
  SELECT rp."ssot__ProductId__c" AS product_id, rp."KQ_ProductId__c" AS product_key,
    COUNT(*) AS return_lines, COUNT(rp."ssot__ReturnedQuantityCount__c") AS quantity_lines,
    SUM(rp."ssot__ReturnedQuantityCount__c") AS known_units
  FROM returns r JOIN "ssot__ReturnOrderProduct__dlm" rp ON {{return_line_identity_predicate}}
  WHERE {{return_line_source_predicate}}
  GROUP BY rp."ssot__ProductId__c", rp."KQ_ProductId__c"
), metrics AS (
  SELECT r.product_id, r.product_key, r.return_lines,
    CASE WHEN r.quantity_lines = r.return_lines THEN r.known_units ELSE NULL END AS returned_units,
    CASE WHEN o.order_lines IS NULL THEN 0
      WHEN o.quantity_lines = o.order_lines THEN o.known_units ELSE NULL END AS ordered_units
  FROM returned r
  LEFT JOIN ordered o ON o.product_id = r.product_id
    AND (o.product_key = r.product_key OR (o.product_key IS NULL AND r.product_key IS NULL))
), totals AS (
  -- The store's unit return rate over every ordered and returned unit, before the limit.
  SELECT CASE WHEN SUM(quantity_lines) = SUM(order_lines) THEN SUM(known_units) END
      AS store_ordered_units,
    (SELECT CASE WHEN SUM(quantity_lines) = SUM(return_lines) THEN SUM(known_units) END
     FROM returned) AS store_returned_units
  FROM ordered
)
SELECT s.*, p."ssot__Name__c" AS product_name,
  CASE WHEN s.ordered_units > 0 THEN 100.0 * s.returned_units / s.ordered_units END
    AS return_rate_percent,
  t.store_ordered_units, t.store_returned_units,
  CASE WHEN t.store_ordered_units > 0
    THEN 100.0 * t.store_returned_units / t.store_ordered_units END AS store_return_rate_percent,
  (SELECT COUNT(*) FROM returned) AS returned_products
FROM metrics s CROSS JOIN totals t
LEFT JOIN "ssot__GoodsProduct__dlm" p ON {{sales_product_identity_predicate}}
ORDER BY s.returned_units DESC NULLS LAST, LOWER(p."ssot__Name__c") ASC NULLS LAST,
  s.product_id, s.product_key
LIMIT {{limit_integer}}
