-- PP-4's "Who's buying it": one product's line sales by customer type, current and prior range.
-- Membership is the segment anchor's: validated_segment_expression and its unique join, read
-- against the order row `o`, one label per account. Header and line fragments come from the
-- same selected source, so NULL order keys match each other.
WITH orders AS (
  {{order_headers_cte_body}}
), lines AS (
  {{order_lines_cte_body}}
), product_lines AS (
  SELECT o.order_id, o.order_key, o.account_id, o.account_key, l.line_amount, l.units,
    {{validated_segment_expression}} AS segment_key,
    CASE WHEN o.order_date >= {{current_start_timestamp}} THEN 1 ELSE 0 END AS is_current
  FROM orders o
  JOIN lines l ON l.order_id = o.order_id
    AND (l.order_key = o.order_key OR (l.order_key IS NULL AND o.order_key IS NULL))
  {{validated_unique_segment_join}}
  WHERE ({{validated_product_membership_predicate}})
    AND o.order_date >= {{prior_start_timestamp}}
    AND (o.order_date >= {{current_start_timestamp}} OR o.order_date < {{prior_end_timestamp}})
)
SELECT segment_key, CASE WHEN is_current = 1 THEN 'current' ELSE 'prior' END AS period,
  COUNT(*) AS lines, COUNT(DISTINCT account_id || '|' || COALESCE(account_key, '')) AS customers,
  CASE WHEN COUNT(line_amount) = COUNT(*) THEN SUM(line_amount) ELSE NULL END AS revenue,
  CASE WHEN COUNT(units) = COUNT(*) THEN SUM(units) ELSE NULL END AS units
FROM product_lines
GROUP BY segment_key, is_current
ORDER BY segment_key ASC NULLS LAST, is_current DESC
-- A segment absent from a period has no row; it is zero only after full source coverage.
-- Missing amounts stay NULL, so a segment's share or change is withheld, not computed as zero.
