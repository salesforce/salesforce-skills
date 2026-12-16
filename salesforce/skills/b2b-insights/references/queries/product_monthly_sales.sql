-- Monthly sales for PP-5 rows already ranked: per qualified product and month from
-- current_start_timestamp to end_timestamp, summed over the product's lines. A month with no
-- line has no row and reads 0; a month with a line lacking an amount has NULL sales.
-- shown_product_predicate names only the shown rows; never widen it to other products.
WITH lines AS (
  {{order_lines_cte_body}}
)
SELECT l.product_id, l.product_key, date_trunc('month', l.order_date AT TIME ZONE {{report_timezone_literal}}) AS bucket,
  COUNT(*) AS line_count,
  CASE WHEN COUNT(l.line_amount) = COUNT(*) THEN SUM(l.line_amount) ELSE NULL END AS revenue
FROM lines l
WHERE ({{shown_product_predicate}}) AND l.order_date >= {{current_start_timestamp}}
GROUP BY l.product_id, l.product_key, date_trunc('month', l.order_date AT TIME ZONE {{report_timezone_literal}})
ORDER BY l.product_id, l.product_key, bucket
