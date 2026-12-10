-- Risk reason for AH-4 at-risk rows already ranked: per qualified account, the product with the
-- largest prior-range line sales and no line at all in the current range.
-- Header and line fragments come from the same selected source, so NULL order keys match.
-- shown_account_predicate names only the shown rows; never widen it to other accounts.
WITH orders AS (
  {{order_headers_cte_body}}
), lines AS (
  {{order_lines_cte_body}}
), account_lines AS (
  SELECT o.account_id, o.account_key, l.product_id, l.product_key, l.line_amount,
    CASE WHEN o.order_date >= {{current_start_timestamp}} THEN 1 ELSE 0 END AS is_current
  FROM orders o
  JOIN lines l ON l.order_id = o.order_id
    AND (l.order_key = o.order_key OR (l.order_key IS NULL AND o.order_key IS NULL))
  WHERE ({{shown_account_predicate}})
    AND o.order_date >= {{prior_start_timestamp}} AND l.product_id IS NOT NULL
    AND (o.order_date >= {{current_start_timestamp}} OR o.order_date < {{prior_end_timestamp}})
), product_history AS (
  SELECT account_id, account_key, product_id, product_key, MAX(is_current) AS bought_current,
    CASE WHEN COUNT(line_amount) = COUNT(*)
      THEN SUM(CASE WHEN is_current = 0 THEN line_amount ELSE 0 END) ELSE NULL END AS prior_sales
  FROM account_lines GROUP BY account_id, account_key, product_id, product_key
), stopped AS (
  SELECT h.*, ROW_NUMBER() OVER (PARTITION BY account_id, account_key
    ORDER BY prior_sales DESC NULLS LAST, product_id, product_key) AS stopped_rank
  FROM product_history h WHERE bought_current = 0
)
SELECT s.account_id, s.account_key, s.product_id, s.product_key, s.prior_sales,
  p."ssot__Name__c" AS product_name
FROM stopped s
LEFT JOIN "ssot__GoodsProduct__dlm" p ON {{sales_product_identity_predicate}}
WHERE s.stopped_rank = 1
-- An account with no row bought every prior product again; its reason is blank.
