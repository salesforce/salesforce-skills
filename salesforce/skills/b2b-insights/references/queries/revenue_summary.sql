-- Order-header revenue/AOV, once per order; amount field = approved product total OR grand total.
-- Adapt grouping for daily/monthly trends; keep independent overall coverage/total.
WITH orders AS (
  {{order_headers_cte_body}}
), periodized AS (
  SELECT orders.*,
    CASE WHEN order_date >= {{current_start_timestamp}} THEN 1 ELSE 0 END AS is_current
  FROM orders
  WHERE order_date >= {{current_start_timestamp}} OR order_date < {{prior_end_timestamp}}
)
SELECT CASE WHEN is_current = 1 THEN 'current' ELSE 'prior' END AS period,
  COUNT(*) AS order_count, COUNT(order_amount) AS orders_with_amount,
  SUM(CASE WHEN order_id IS NULL THEN 1 ELSE 0 END) AS orders_without_identity,
  CASE WHEN COUNT(order_amount) = COUNT(*) THEN SUM(order_amount) ELSE NULL END AS revenue,
  CASE WHEN COUNT(order_amount) = COUNT(*) THEN SUM(order_amount) / NULLIF(COUNT(*), 0) ELSE NULL END AS aov
FROM periodized
GROUP BY is_current
ORDER BY is_current
