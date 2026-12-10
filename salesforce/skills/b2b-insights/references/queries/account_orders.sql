-- AH-8 first and last order for one profiled account over the confirmed history.
-- scan_start_timestamp is the confirmed history start; end_timestamp is the day after the as-of.
-- The last order is the latest order_date, ties broken by qualified order identity, so the
-- last-order line read names exactly one order. order_count is distinct orders in the history.
WITH orders AS (
  {{order_headers_cte_body}}
), account_orders AS (
  SELECT o.*, MIN(o.order_date) OVER () AS first_order_date, COUNT(*) OVER () AS order_count,
    ROW_NUMBER() OVER (ORDER BY o.order_date DESC, o.order_id DESC, o.order_key DESC) AS recency_rank
  FROM orders o
  WHERE ({{profile_account_predicate}})
)
SELECT first_order_date, order_date AS last_order_date, order_count,
  order_id AS last_order_id, order_key AS last_order_key, order_amount AS last_order_amount
FROM account_orders
WHERE recency_rank = 1
-- No row: the account has no order in the confirmed history.
