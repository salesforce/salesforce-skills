-- Store health accounts line and Account retention, one row over the confirmed history.
-- scan_start_timestamp is the confirmed history start, so a new account's first order in it
-- is its first in the store's history. Accounts group by qualified identity; orders without a
-- bill-to account are counted apart. inactivity_cutoff_timestamp is the AH-3 cutoff (90 days
-- before the as-of date by default). at_risk_accounts counts the accounts at_risk_accounts.sql
-- lists under the same agreed_risk_predicate, before its LIMIT, over the same metric columns.
-- The *_change_percent columns are the dashboard's arrows, current against prior: accounts over
-- active and prior accounts, revenue and AOV as revenue_summary.sql computes them over all of
-- the store's orders; NULL with no prior baseline or a missing amount.
WITH orders AS (
  {{order_headers_cte_body}}
), account_history AS (
  SELECT account_id, account_key, MIN(order_date) AS first_order_date, MAX(order_date) AS last_order_date,
    SUM(CASE WHEN order_date >= {{current_start_timestamp}} THEN 1 ELSE 0 END) AS current_orders,
    SUM(CASE WHEN order_date >= {{current_start_timestamp}} AND order_amount IS NULL THEN 1 ELSE 0 END) AS missing_current_amounts,
    SUM(CASE WHEN order_date >= {{current_start_timestamp}} THEN order_amount ELSE 0 END) AS current_known_revenue,
    SUM(CASE WHEN order_date >= {{prior_start_timestamp}} AND order_date < {{prior_end_timestamp}} THEN 1 ELSE 0 END) AS prior_orders,
    SUM(CASE WHEN order_date >= {{prior_start_timestamp}} AND order_date < {{prior_end_timestamp}} AND order_amount IS NULL THEN 1 ELSE 0 END) AS missing_prior_amounts,
    SUM(CASE WHEN order_date >= {{prior_start_timestamp}} AND order_date < {{prior_end_timestamp}} THEN order_amount ELSE 0 END) AS prior_known_revenue
  FROM orders WHERE account_id IS NOT NULL GROUP BY account_id, account_key
), metrics AS (
  SELECT *, CASE WHEN missing_current_amounts = 0 THEN current_known_revenue ELSE NULL END AS current_revenue,
    CASE WHEN missing_prior_amounts = 0 THEN prior_known_revenue ELSE NULL END AS prior_revenue
  FROM account_history
), ranked_metrics AS (
  SELECT *, prior_revenue - current_revenue AS spending_loss,
    CASE WHEN prior_revenue > 0 AND current_revenue IS NOT NULL
      THEN 100.0 * (prior_revenue - current_revenue) / prior_revenue
      ELSE NULL END AS decline_percent
  FROM metrics
), store_periods AS (
  SELECT CASE WHEN order_date >= {{current_start_timestamp}} THEN 1 ELSE 0 END AS is_current,
    COUNT(*) AS order_count,
    CASE WHEN COUNT(order_amount) = COUNT(*) THEN SUM(order_amount) ELSE NULL END AS revenue
  FROM orders WHERE order_date >= {{prior_start_timestamp}}
    AND (order_date >= {{current_start_timestamp}} OR order_date < {{prior_end_timestamp}})
  GROUP BY CASE WHEN order_date >= {{current_start_timestamp}} THEN 1 ELSE 0 END
), store_revenue AS (
  SELECT MAX(CASE WHEN is_current = 1 THEN revenue END) AS current_revenue,
    MAX(CASE WHEN is_current = 1 THEN revenue / order_count END) AS current_aov,
    MAX(CASE WHEN is_current = 0 THEN revenue END) AS prior_revenue,
    MAX(CASE WHEN is_current = 0 THEN revenue / order_count END) AS prior_aov
  FROM store_periods
), area AS (
  SELECT COUNT(*) AS history_accounts,
    COUNT(CASE WHEN current_orders > 0 THEN 1 END) AS active_accounts,
    COUNT(CASE WHEN prior_orders > 0 THEN 1 END) AS prior_accounts,
    COUNT(CASE WHEN prior_orders > 0 AND current_orders > 0 THEN 1 END) AS retained_accounts,
    COUNT(CASE WHEN current_orders > 0 AND first_order_date >= {{current_start_timestamp}} THEN 1 END) AS new_accounts,
    COUNT(CASE WHEN current_orders >= 2 THEN 1 END) AS repeat_accounts,
    COUNT(CASE WHEN last_order_date < {{inactivity_cutoff_timestamp}} THEN 1 END) AS inactive_accounts,
    COUNT(CASE WHEN {{agreed_risk_predicate}} THEN 1 END) AS at_risk_accounts,
    (SELECT COUNT(*) FROM orders WHERE account_id IS NULL AND order_date >= {{current_start_timestamp}})
      AS current_orders_without_account
  FROM ranked_metrics
)
SELECT area.*,
  CASE WHEN prior_accounts = 0 THEN NULL
    ELSE 100.0 * retained_accounts / prior_accounts END AS retention_score,
  CASE WHEN active_accounts = 0 THEN NULL
    ELSE 100.0 * repeat_accounts / active_accounts END AS repeat_percent,
  CASE WHEN prior_accounts = 0 THEN NULL
    ELSE 100.0 * (active_accounts - prior_accounts) / prior_accounts END AS accounts_change_percent,
  CASE WHEN r.prior_revenue > 0 AND r.current_revenue IS NOT NULL
    THEN 100.0 * (r.current_revenue - r.prior_revenue) / r.prior_revenue
    ELSE NULL END AS revenue_change_percent,
  CASE WHEN r.prior_aov > 0 AND r.current_aov IS NOT NULL
    THEN 100.0 * (r.current_aov - r.prior_aov) / r.prior_aov
    ELSE NULL END AS aov_change_percent
FROM area CROSS JOIN store_revenue r
-- Account retention is retained_accounts / prior_accounts × 100; with no prior accounts it has
-- no evidence and retention_score is NULL. repeat_percent is the accounts line's repeat buyers.
