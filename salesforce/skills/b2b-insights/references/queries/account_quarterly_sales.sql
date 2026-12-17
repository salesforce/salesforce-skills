-- AH-8 revenue by quarter for one profiled account: the running quarter and the two before it.
-- scan_start_timestamp is the earliest of those quarters' start; end_timestamp is the day after
-- the as-of date. A quarter with no row had no order: zero sales only after a complete run.
-- profile_account_predicate names the one profiled account; never widen it.
-- same_days_revenue is each quarter's sales in its first quarter_elapsed_days_integer days, the
-- running quarter's elapsed days, so the running quarter compares with an equal span before it.
WITH orders AS (
  {{order_headers_cte_body}}
), quartered AS (
  SELECT o.*, date_trunc('quarter', o.order_date AT TIME ZONE {{report_timezone_literal}}) AS quarter_start,
    CASE WHEN o.order_date AT TIME ZONE {{report_timezone_literal}} < date_add('day', {{quarter_elapsed_days_integer}},
      date_trunc('quarter', o.order_date AT TIME ZONE {{report_timezone_literal}})) THEN 1 ELSE 0 END AS in_same_days
  FROM orders o
  WHERE ({{profile_account_predicate}})
)
SELECT quarter_start, COUNT(*) AS order_count, COUNT(order_amount) AS orders_with_amount,
  CASE WHEN COUNT(order_amount) = COUNT(*) THEN SUM(order_amount) ELSE NULL END AS revenue,
  CASE WHEN COUNT(CASE WHEN in_same_days = 1 THEN order_amount END)
      = SUM(in_same_days)
    THEN SUM(CASE WHEN in_same_days = 1 THEN order_amount ELSE 0 END) ELSE NULL END
    AS same_days_revenue
FROM quartered
GROUP BY quarter_start
ORDER BY quarter_start
