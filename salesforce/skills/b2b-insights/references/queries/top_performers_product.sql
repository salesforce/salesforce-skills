-- Aggregate by qualified product identity; the unique qualified product name only breaks ties.
-- line_amount_expression is approved raw line measure or verified unit-price * quantity.
WITH lines AS (
  {{order_lines_cte_body}}
), agg AS (
  SELECT product_id, product_key,
    SUM(CASE WHEN order_date >= {{current_start_timestamp}} THEN 1 ELSE 0 END) AS current_lines,
    SUM(CASE WHEN order_date >= {{current_start_timestamp}} AND line_amount IS NOT NULL THEN 1 ELSE 0 END) AS current_amount_lines,
    SUM(CASE WHEN order_date >= {{current_start_timestamp}} THEN line_amount ELSE NULL END) AS current_known_amount,
    SUM(CASE WHEN order_date >= {{prior_start_timestamp}} AND order_date < {{prior_end_timestamp}} THEN 1 ELSE 0 END) AS prior_lines,
    SUM(CASE WHEN order_date >= {{prior_start_timestamp}} AND order_date < {{prior_end_timestamp}} AND line_amount IS NOT NULL THEN 1 ELSE 0 END) AS prior_amount_lines,
    SUM(CASE WHEN order_date >= {{prior_start_timestamp}} AND order_date < {{prior_end_timestamp}} THEN line_amount ELSE NULL END) AS prior_known_amount,
    SUM(CASE WHEN order_date >= {{current_start_timestamp}} THEN units ELSE NULL END) AS current_known_units,
    SUM(CASE WHEN order_date >= {{current_start_timestamp}} AND units IS NULL THEN 1 ELSE 0 END) AS missing_quantity_lines
  FROM lines GROUP BY product_id, product_key
), metrics AS (
  SELECT *,
    CASE WHEN current_lines = 0 THEN 0 WHEN missing_quantity_lines = 0 THEN current_known_units ELSE NULL END AS current_units,
    CASE WHEN current_lines = 0 THEN 0 WHEN current_lines = current_amount_lines THEN current_known_amount ELSE NULL END AS current_revenue,
    CASE WHEN prior_lines = 0 THEN 0 WHEN prior_lines = prior_amount_lines THEN prior_known_amount ELSE NULL END AS prior_revenue
  FROM agg
)
SELECT s.*, p."ssot__Name__c" AS product_name,
  CASE WHEN prior_revenue > 0 THEN 100.0 * (current_revenue - prior_revenue) / prior_revenue ELSE NULL END AS growth_percent
FROM metrics s
LEFT JOIN "ssot__GoodsProduct__dlm" p ON {{sales_product_identity_predicate}}
ORDER BY {{ranking_identifier}} DESC NULLS LAST, LOWER(p."ssot__Name__c") ASC NULLS LAST,
  product_id, product_key
LIMIT {{limit_integer}}
