-- Store health Revenue trend: the SP-4 buckets of the window [current_start, end), once per
-- order, by date_trunc(bucket_unit_literal) of the order's time in report_timezone_literal.
-- A bucket with no orders has no row; it is zero only after full source coverage. Missing
-- amounts keep a bucket's revenue and AOV NULL.
WITH orders AS (
  {{order_headers_cte_body}}
)
SELECT date_trunc({{bucket_unit_literal}},
    order_date AT TIME ZONE {{report_timezone_literal}}) AS bucket,
  COUNT(*) AS order_count, COUNT(order_amount) AS orders_with_amount,
  CASE WHEN COUNT(order_amount) = COUNT(*) THEN SUM(order_amount) ELSE NULL END AS revenue,
  CASE WHEN COUNT(order_amount) = COUNT(*) THEN SUM(order_amount) / NULLIF(COUNT(*), 0) ELSE NULL END AS aov
FROM orders
WHERE order_date >= {{current_start_timestamp}}
GROUP BY date_trunc({{bucket_unit_literal}}, order_date AT TIME ZONE {{report_timezone_literal}})
ORDER BY bucket
