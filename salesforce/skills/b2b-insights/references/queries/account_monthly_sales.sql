-- Monthly sales for AH-4 at-risk rows already ranked: per qualified account and month from
-- prior_start_timestamp to end_timestamp, gross product sales once per order. A month with no
-- order has no row and reads 0; a month with an order lacking an amount has NULL sales.
-- shown_account_predicate names only the shown rows; never widen it to other accounts.
WITH orders AS (
  {{order_headers_cte_body}}
)
SELECT o.account_id, o.account_key,
  date_trunc('month', o.order_date AT TIME ZONE {{report_timezone_literal}}) AS bucket,
  COUNT(*) AS order_count,
  CASE WHEN COUNT(o.order_amount) = COUNT(*) THEN SUM(o.order_amount) ELSE NULL END AS revenue
FROM orders o
WHERE ({{shown_account_predicate}}) AND o.order_date >= {{prior_start_timestamp}}
GROUP BY o.account_id, o.account_key,
  date_trunc('month', o.order_date AT TIME ZONE {{report_timezone_literal}})
ORDER BY o.account_id, o.account_key, bucket
