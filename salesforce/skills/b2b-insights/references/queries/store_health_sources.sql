-- Store health only, beside the source check: the data sources of the store's returns, their
-- lines and the inventory at the store's locations, with no window or source filter, so the
-- dashboard's anchors need no source discovery of their own. Returns are the store's by
-- order, as in store_health_products.sql. Each *_source_list is a quoted literal list for its
-- IN (...) source predicate, NULL when the entity has no sourced rows; unsourced_* count rows
-- with no source. The *_timestamp columns are the quarter-to-date window as of the local date
-- of the store's latest order to date (store_last_order_at in the source check), each local
-- midnight in report_timezone_literal written as a UTC TIMESTAMP literal; NULL when the store
-- has no orders.
-- The prior range is the previous calendar quarter to the same day: prior_start_timestamp is its
-- first day and prior_end_timestamp as many days later as the window has, capped at the window's
-- start, so an ended quarter is compared with the whole previous one.
-- elapsed_days and quarter_days are the window's days through the as-of date and the quarter's
-- days, for the run-rate projection.
WITH store_orders AS (
  SELECT so."ssot__Id__c" AS order_id, so."KQ_Id__c" AS order_key
  FROM "ssot__SalesOrder__dlm" so
  WHERE so."ssot__SalesStoreId__c" = {{store_id_literal}}
), store_returns AS (
  SELECT ro."ssot__Id__c" AS return_id, ro."KQ_Id__c" AS return_key,
    ro."ssot__DataSourceId__c" AS source
  FROM "ssot__ReturnOrder__dlm" ro JOIN store_orders o ON {{return_order_identity_predicate}}
), return_sources AS (
  SELECT source, COUNT(*) AS n FROM store_returns GROUP BY source
), return_line_sources AS (
  SELECT rp."ssot__DataSourceId__c" AS source, COUNT(*) AS n
  FROM store_returns r JOIN "ssot__ReturnOrderProduct__dlm" rp ON {{return_line_identity_predicate}}
  GROUP BY rp."ssot__DataSourceId__c"
), inventory_sources AS (
  SELECT inv."ssot__DataSourceId__c" AS source, COUNT(*) AS n
  FROM "ssot__LocationProductInventoryChange__dlm" inv
  WHERE inv."ssot__ExternalLocationIdentifier__c" IN ({{location_literal_list}})
  GROUP BY inv."ssot__DataSourceId__c"
), store_as_of AS (
  SELECT date_trunc('day', last_order_at AT TIME ZONE {{report_timezone_literal}}) AS as_of_day
  FROM (SELECT MAX(so."ssot__CreatedDate__c") AS last_order_at FROM "ssot__SalesOrder__dlm" so
        WHERE so."ssot__SalesStoreId__c" = {{store_id_literal}}
          AND so."ssot__CreatedDate__c" <= CURRENT_TIMESTAMP) l
), window_days AS (
  SELECT date_add('day', 1, as_of_day) AS end_day, date_trunc('quarter', as_of_day) AS current_day,
    EXTRACT(DOY FROM as_of_day) - EXTRACT(DOY FROM date_trunc('quarter', as_of_day)) + 1
      AS elapsed_days
  FROM store_as_of
), quarter_end AS (
  SELECT window_days.*, date_add('day', -1, date_add('month', 3, current_day)) AS last_day
  FROM window_days
), quarter_days AS (
  SELECT quarter_end.*, EXTRACT(DOY FROM last_day) - EXTRACT(DOY FROM current_day) + 1
    AS quarter_days
  FROM quarter_end
), window_bounds AS (
  SELECT end_day, current_day, elapsed_days, quarter_days,
    date_add('month', -3, current_day) AS prior_day,
    CASE WHEN date_add('day', elapsed_days, date_add('month', -3, current_day)) < current_day
      THEN date_add('day', elapsed_days, date_add('month', -3, current_day))
      ELSE current_day END AS prior_end_day,
    date_add('year', -1, end_day) AS trailing_year_day,
    date_add('day', -90, end_day) AS account_cutoff_day,
    date_add('day', -60, end_day) AS product_cutoff_day
  FROM quarter_days
), window_utc AS (
  SELECT elapsed_days, quarter_days,
    end_day AT TIME ZONE {{report_timezone_literal}} AT TIME ZONE 'UTC' AS end_at,
    current_day AT TIME ZONE {{report_timezone_literal}} AT TIME ZONE 'UTC' AS current_at,
    prior_day AT TIME ZONE {{report_timezone_literal}} AT TIME ZONE 'UTC' AS prior_at,
    prior_end_day AT TIME ZONE {{report_timezone_literal}} AT TIME ZONE 'UTC' AS prior_end_at,
    trailing_year_day AT TIME ZONE {{report_timezone_literal}} AT TIME ZONE 'UTC' AS trailing_year_at,
    account_cutoff_day AT TIME ZONE {{report_timezone_literal}} AT TIME ZONE 'UTC' AS account_cutoff_at,
    product_cutoff_day AT TIME ZONE {{report_timezone_literal}} AT TIME ZONE 'UTC' AS product_cutoff_at
  FROM window_bounds
)
SELECT r.source_list AS return_source_list, r.unsourced AS unsourced_returns,
  rl.source_list AS return_line_source_list, rl.unsourced AS unsourced_return_lines,
  i.source_list AS inventory_source_list, i.unsourced AS unsourced_inventory_rows,
  'TIMESTAMP ''' || to_char(w.end_at, 'YYYY-MM-DD HH24:MI:SS') || '''' AS end_timestamp,
  'TIMESTAMP ''' || to_char(w.current_at, 'YYYY-MM-DD HH24:MI:SS') || '''' AS current_start_timestamp,
  'TIMESTAMP ''' || to_char(w.prior_at, 'YYYY-MM-DD HH24:MI:SS') || '''' AS prior_start_timestamp,
  'TIMESTAMP ''' || to_char(w.prior_end_at, 'YYYY-MM-DD HH24:MI:SS') || '''' AS prior_end_timestamp,
  'TIMESTAMP ''' || to_char(w.trailing_year_at, 'YYYY-MM-DD HH24:MI:SS') || '''' AS trailing_year_start_timestamp,
  'TIMESTAMP ''' || to_char(w.account_cutoff_at, 'YYYY-MM-DD HH24:MI:SS') || '''' AS account_inactivity_cutoff_timestamp,
  'TIMESTAMP ''' || to_char(w.product_cutoff_at, 'YYYY-MM-DD HH24:MI:SS') || '''' AS product_inactivity_cutoff_timestamp,
  'TIMESTAMP ''' || to_char(CASE WHEN w.prior_at < w.product_cutoff_at THEN w.prior_at
    ELSE w.product_cutoff_at END, 'YYYY-MM-DD HH24:MI:SS') || '''' AS product_scan_start_timestamp,
  w.elapsed_days, w.quarter_days
FROM (SELECT string_agg('''' || replace(source, '''', '''''') || '''', ', ' ORDER BY source) AS source_list,
        COALESCE(SUM(CASE WHEN source IS NULL THEN n END), 0) AS unsourced
      FROM return_sources) r
CROSS JOIN (SELECT string_agg('''' || replace(source, '''', '''''') || '''', ', ' ORDER BY source) AS source_list,
        COALESCE(SUM(CASE WHEN source IS NULL THEN n END), 0) AS unsourced
      FROM return_line_sources) rl
CROSS JOIN (SELECT string_agg('''' || replace(source, '''', '''''') || '''', ', ' ORDER BY source) AS source_list,
        COALESCE(SUM(CASE WHEN source IS NULL THEN n END), 0) AS unsourced
      FROM inventory_sources) i
CROSS JOIN window_utc w
