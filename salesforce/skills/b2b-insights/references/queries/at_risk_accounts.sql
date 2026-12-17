-- Account history uses distinct eligible orders and a fixed as-of, not transform recency.
-- scan_start_timestamp is confirmed history start, not merely the spending-comparison start.
-- Accounts group by qualified identity; orders without a bill-to account are excluded.
-- The prevalidated unique qualified Account name breaks metric ties before LIMIT.
WITH orders AS (
  {{order_headers_cte_body}}
), account_history AS (
  SELECT account_id, account_key, MAX(order_date) AS last_order_date, COUNT(*) AS orders_in_history,
    SUM(CASE WHEN order_date >= {{current_start_timestamp}} THEN 1 ELSE 0 END) AS current_orders,
    SUM(CASE WHEN order_date >= {{current_start_timestamp}} AND order_amount IS NULL THEN 1 ELSE 0 END) AS missing_current_amounts,
    SUM(CASE WHEN order_date >= {{current_start_timestamp}} THEN order_amount ELSE 0 END) AS current_known_revenue,
    SUM(CASE WHEN order_date >= {{prior_start_timestamp}} AND order_date < {{prior_end_timestamp}} THEN 1 ELSE 0 END) AS prior_orders,
    SUM(CASE WHEN order_date >= {{prior_start_timestamp}} AND order_date < {{prior_end_timestamp}} AND order_amount IS NULL THEN 1 ELSE 0 END) AS missing_prior_amounts,
    SUM(CASE WHEN order_date >= {{prior_start_timestamp}} AND order_date < {{prior_end_timestamp}} THEN order_amount ELSE 0 END) AS prior_known_revenue,
    -- Trailing year: cadence is whole days from year_first_order_date to last_order_date / (year_orders - 1).
    SUM(CASE WHEN order_date >= {{trailing_year_start_timestamp}} THEN 1 ELSE 0 END) AS year_orders,
    MIN(CASE WHEN order_date >= {{trailing_year_start_timestamp}} THEN order_date END) AS year_first_order_date,
    SUM(CASE WHEN order_date >= {{trailing_year_start_timestamp}} AND order_amount IS NULL THEN 1 ELSE 0 END) AS missing_year_amounts,
    SUM(CASE WHEN order_date >= {{trailing_year_start_timestamp}} THEN order_amount ELSE 0 END) AS year_known_revenue
  FROM orders WHERE account_id IS NOT NULL GROUP BY account_id, account_key
), metrics AS (
  SELECT *, CASE WHEN missing_current_amounts = 0 THEN current_known_revenue ELSE NULL END AS current_revenue,
    CASE WHEN missing_prior_amounts = 0 THEN prior_known_revenue ELSE NULL END AS prior_revenue,
    CASE WHEN missing_year_amounts = 0 THEN year_known_revenue ELSE NULL END AS year_revenue
  FROM account_history
), ranked_metrics AS (
  SELECT *, prior_revenue - current_revenue AS spending_loss,
    CASE WHEN prior_revenue > 0 AND current_revenue IS NOT NULL
      THEN 100.0 * (prior_revenue - current_revenue) / prior_revenue
      ELSE NULL END AS decline_percent
  FROM metrics
)
SELECT r.*, a."ssot__Name__c" AS account_name FROM ranked_metrics r
LEFT JOIN "ssot__Account__dlm" a ON {{account_identity_predicate}}
WHERE {{agreed_risk_predicate}}
ORDER BY {{risk_ranking_identifier}} {{risk_sort_direction}} NULLS LAST{{validated_risk_tiebreakers}},
  LOWER(a."ssot__Name__c") ASC NULLS LAST, account_id, account_key
LIMIT {{limit_integer}}
-- Inactivity: last_order_date ASC; decline: decline_percent DESC, spending_loss DESC.
-- Sort before LIMIT. For combined risk types use separately ranked tables, not a mixed score.
-- Nonmonetary variants remove monetary fields/CTEs and decline rankings before execution.
