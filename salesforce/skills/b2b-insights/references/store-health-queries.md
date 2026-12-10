# Store health queries

Every query the skill's store health queries send, in one file: the
source check, the order header and line fragments for both sources, and each anchor,
under its file name. Each is the same text as the file it names.

## Dashboard bindings

Bind the dashboard's queries from these tables; they follow the
[construction rules](sql-patterns.md), so nothing here needs working out again. Every
timestamp is local midnight in `report_timezone_literal`, written in UTC as
`TIMESTAMP 'YYYY-MM-DD HH:MM:SS'`. The as-of date is the local date of the source check's
`store_last_order_at`. For quarter to date, the default, take each timestamp from
`store_health_sources.sql`'s row as returned, in the column the table names: no date
math. Work them out from the table only for another period. Example: as-of 10/27/2026 in
`America/Los_Angeles`, quarter to date.

| Value | Its `store_health_sources.sql` column | Local midnight of | Example |
|---|---|---|---|
| `end_timestamp`, `observation_cutoff_timestamp` | `end_timestamp` | the day after the as-of date | `2026-10-28 07:00:00` |
| `current_start_timestamp` | `current_start_timestamp` | the window's first day | `2026-10-01 07:00:00` |
| `prior_start_timestamp` | `prior_start_timestamp` | the prior range's first day: the previous calendar month, quarter or year's first day; for any other window, as many days before the window as it has | `2026-07-01 07:00:00` |
| `prior_end_timestamp` | `prior_end_timestamp` | the day after the prior range: as many days after the prior start as the window has, at most the current start, so an ended period is compared with the whole previous one; for any other window, the current start | `2026-07-28 07:00:00` |
| `trailing_year_start_timestamp` | `trailing_year_start_timestamp` | the day after the as-of date, one year earlier | `2025-10-28 07:00:00` |
| accounts' `inactivity_cutoff_timestamp` | `account_inactivity_cutoff_timestamp` | 90 days before the day after the as-of date | `2026-07-30 07:00:00` |
| products' `inactivity_cutoff_timestamp` | `product_inactivity_cutoff_timestamp` | 60 days before the day after the as-of date | `2026-08-29 07:00:00` |

`scan_start_timestamp` differs by query: the source check's is `TIMESTAMP '2000-01-01
00:00:00'`, as the history start isn't known before it; the history start is the source
check's `store_first_order_at` as returned.

| Query | Fragment | `scan_start_timestamp` | Its other bindings |
|---|---|---|---|
| `revenue_summary.sql` | headers | prior start | `prior_end_timestamp` as above; on the card, the current start, for the whole previous period's average order value |
| `store_revenue_trend.sql` | headers | current start | `bucket_unit_literal` by the trend grain (`'day'` for a window up to 31 days, `'month'` for a longer quarter to date) |
| `store_health_accounts.sql` | headers | history start | `agreed_risk_predicate` `decline_percent >= 50` |
| `store_health_products.sql` | lines | the earlier of prior start and the products' cutoff (`product_scan_start_timestamp`) | `location_literal_list` from the location read, `catalog_product_predicate` |
| `at_risk_accounts.sql` | headers | history start | `agreed_risk_predicate` `r.decline_percent >= 50`, `risk_ranking_identifier` `r.decline_percent`, `risk_sort_direction` `DESC`, `validated_risk_tiebreakers` `, r.spending_loss DESC NULLS LAST`, `limit_integer` `5` |
| `stopped_products.sql` | headers and lines | prior start | `shown_account_predicate` |
| `account_monthly_sales.sql` | headers | prior start | `shown_account_predicate` |

The fragments take `store_id_literal`, `scan_start_timestamp` and `end_timestamp`, the
source predicates from the source check, `order_amount_field` `"ssot__TotalProductAmount__c"`
and, on lines, `line_amount_expression` for the selected source. The identity predicates:

| Binding | Value |
|---|---|
| `account_identity_predicate` | `r.account_id = a."ssot__Id__c" AND r.account_key IS NOT DISTINCT FROM a."KQ_Id__c"` |
| `sales_product_identity_predicate` | `s.product_id = p."ssot__Id__c" AND s.product_key IS NOT DISTINCT FROM p."KQ_Id__c"` |
| `inventory_product_identity_predicate` | `i.sku = p."ssot__ProductSKU__c" AND p."ssot__ProductSKU__c" IN (SELECT "ssot__ProductSKU__c" FROM "ssot__GoodsProduct__dlm" GROUP BY "ssot__ProductSKU__c" HAVING COUNT(*) = 1)` |
| `return_order_identity_predicate` | `ro."ssot__SalesOrderId__c" = o.order_id AND ro."KQ_SalesOrderId__c" IS NOT DISTINCT FROM o.order_key` |
| `return_line_identity_predicate` | `rp."ssot__ReturnOrderId__c" = r.return_id AND rp."KQ_ReturnOrderId__c" IS NOT DISTINCT FROM r.return_key` |
| `sales_shipping_product_predicate` | `COALESCE(l.product_id, '') IN (<shipping product IDs>)`, `1=0` when there are none or the read fails |
| `line_shipping_product_predicate` | `COALESCE(li."ssot__ProductId__c", '') IN (<shipping product IDs>)`, `1=0` likewise |
| `transform_shipping_product_predicate` | `COALESCE(t."ssot__ProductID__c", '') IN (<shipping product IDs>)`, `1=0` likewise |
| `catalog_product_predicate` | `COALESCE(product_id, '') IN (<catalog product IDs>)`, `CAST(NULL AS BOOLEAN)` when the catalog read leaves the catalog unavailable, never `1=0`, which reads as no catalog product |

The shipping product list is round 1's Salesforce read
`dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query", queryParams: { "q":
"SELECT ProductId FROM OrderDeliveryMethod WHERE ProductId != null" })`; the shipping
product IDs are its distinct `ProductId` values, each quoted, with embedded quotes doubled.
The catalog product IDs are the `Id` values of the
[store catalog and pricing read](catalog-pricing.md)'s catalog products, quoted the same way.

`store_health_sources.sql` takes `store_id_literal`, `location_literal_list`,
`report_timezone_literal` and the return identity predicates. From its row, `return_source_predicate` is
`ro."ssot__DataSourceId__c" IN (<return_source_list>)`, `return_line_source_predicate`
`rp."ssot__DataSourceId__c" IN (<return_line_source_list>)` and `inventory_source_predicate`
`inv."ssot__DataSourceId__c" IN (<inventory_source_list>)`, each list as returned; a NULL list
is `1=0`, as the entity has no rows with a source. Rows with no source are left out by every
predicate: when an `unsourced_*` count is above 0, the Note says how many, and when that
entity's list is NULL its area's score is Unavailable rather than the anchor's column.
`inventory_not_deleted_predicate` follows the
construction rules from the inventory entity's metadata.

## source_check.sql

```sql
-- Pick the sales source once per request scope, before any order or line anchor.
-- 'transform' only when the transform holds every raw order and line in scope, is as current
-- as the raw orders, its ranks give one row per order and per line, and every ranked row
-- still matches the raw row's contents (a later raw update leaves counts and dates unchanged);
-- otherwise 'raw'.
-- Shipping-charge lines are left out of the line comparison on both sides: the transform
-- drops uncategorized shipping lines, and product answers exclude them anyway.
-- Distinct (ID, qualifier) tuples are counted by first row per partition, not by joining
-- the parts into one string, which can collide.
-- store_last_order_at is the store's latest raw order to date (a future-dated order is left
-- out), with no window bound or source filter, across all of the store's sources: the answer's as-of date, so a window that simply ends
-- without orders is not reported as missing data, and the as-of does not move with the
-- source predicate chosen for the analysis. store_first_order_at is its earliest, the
-- confirmed history start, so no other query looks for it.
-- The *_source_list columns are the store's distinct data sources per entity, with no window
-- or source filter, each already a quoted literal list for its IN (...) source predicate;
-- unsourced_* count rows with no source and unkeyed_* rows with no key qualifier.
WITH transform_rows AS (
  SELECT t."ssot__Id__c" AS order_id, t."ssot__Sal_Id__c" AS line_id,
    t."ssot__OrderRank__c" AS order_rank, t."ssot__ProductOrderRank__c" AS line_rank,
    t."ssot__CreatedDate__c" AS created_at,
    CASE WHEN {{transform_shipping_product_predicate}} THEN 1 ELSE 0 END AS shipping_line,
    ROW_NUMBER() OVER (PARTITION BY t."ssot__Id__c", t."KQ_Id__c"
      ORDER BY t."ssot__CreatedDate__c") AS order_row,
    ROW_NUMBER() OVER (PARTITION BY t."ssot__Sal_Id__c", t."KQ_Sal_Id__c"
      ORDER BY t."ssot__CreatedDate__c") AS line_row
  FROM {{sales_transform_table}} t
  WHERE t."ssot__WebStoreId__c" = {{store_id_literal}} AND {{transform_source_predicate}}
    AND t."ssot__CreatedDate__c" >= {{scan_start_timestamp}}
    AND t."ssot__CreatedDate__c" < {{end_timestamp}}
), transform AS (
  SELECT COUNT(CASE WHEN order_id IS NOT NULL AND order_row = 1 THEN 1 END) AS orders,
    SUM(CASE WHEN order_rank = 1 THEN 1 ELSE 0 END) AS order_rank_rows,
    COUNT(CASE WHEN line_id IS NOT NULL AND line_row = 1 AND shipping_line = 0 THEN 1 END) AS lines,
    SUM(CASE WHEN line_rank = 1 AND line_id IS NOT NULL AND shipping_line = 0 THEN 1 ELSE 0 END)
      AS line_rank_rows,
    MAX(created_at) AS last_order_at
  FROM transform_rows
), raw_orders AS (
  SELECT COUNT(*) AS orders, MAX(so."ssot__CreatedDate__c") AS last_order_at
  FROM "ssot__SalesOrder__dlm" so
  WHERE so."ssot__SalesStoreId__c" = {{store_id_literal}} AND {{order_source_predicate}}
    AND so."ssot__CreatedDate__c" >= {{scan_start_timestamp}}
    AND so."ssot__CreatedDate__c" < {{end_timestamp}}
), store_latest AS (
  SELECT MIN(so."ssot__CreatedDate__c") AS first_order_at, MAX(so."ssot__CreatedDate__c") AS last_order_at
  FROM "ssot__SalesOrder__dlm" so
  WHERE so."ssot__SalesStoreId__c" = {{store_id_literal}} AND so."ssot__CreatedDate__c" <= CURRENT_TIMESTAMP
), order_sources AS (
  SELECT so."ssot__DataSourceId__c" AS source, COUNT(*) AS n,
    COUNT(CASE WHEN so."KQ_Id__c" IS NULL THEN 1 END) AS unkeyed
  FROM "ssot__SalesOrder__dlm" so
  WHERE so."ssot__SalesStoreId__c" = {{store_id_literal}}
  GROUP BY so."ssot__DataSourceId__c"
), line_sources AS (
  SELECT li."ssot__DataSourceId__c" AS source, COUNT(*) AS n,
    COUNT(CASE WHEN li."KQ_Id__c" IS NULL THEN 1 END) AS unkeyed
  FROM "ssot__SalesOrder__dlm" so
  JOIN "ssot__SalesOrderProduct__dlm" li ON {{order_line_identity_predicate}}
  WHERE so."ssot__SalesStoreId__c" = {{store_id_literal}}
  GROUP BY li."ssot__DataSourceId__c"
), transform_sources AS (
  SELECT t."DataSource__c" AS source, COUNT(*) AS n,
    COUNT(CASE WHEN t."KQ_Id__c" IS NULL THEN 1 END) AS unkeyed
  FROM {{sales_transform_table}} t
  WHERE t."ssot__WebStoreId__c" = {{store_id_literal}}
  GROUP BY t."DataSource__c"
), sources AS (
  SELECT o.source_list AS order_source_list, o.unsourced AS unsourced_orders,
    o.unkeyed AS unkeyed_orders, l.source_list AS line_source_list,
    l.unsourced AS unsourced_lines, l.unkeyed AS unkeyed_lines,
    x.source_list AS transform_source_list, x.unsourced AS unsourced_transform_rows,
    x.unkeyed AS unkeyed_transform_rows
  FROM (SELECT string_agg('''' || replace(source, '''', '''''') || '''', ', ' ORDER BY source) AS source_list,
          COALESCE(SUM(CASE WHEN source IS NULL THEN n END), 0) AS unsourced,
          COALESCE(SUM(unkeyed), 0) AS unkeyed
        FROM order_sources) o
  CROSS JOIN (SELECT string_agg('''' || replace(source, '''', '''''') || '''', ', ' ORDER BY source) AS source_list,
          COALESCE(SUM(CASE WHEN source IS NULL THEN n END), 0) AS unsourced,
          COALESCE(SUM(unkeyed), 0) AS unkeyed
        FROM line_sources) l
  CROSS JOIN (SELECT string_agg('''' || replace(source, '''', '''''') || '''', ', ' ORDER BY source) AS source_list,
          COALESCE(SUM(CASE WHEN source IS NULL THEN n END), 0) AS unsourced,
          COALESCE(SUM(unkeyed), 0) AS unkeyed
        FROM transform_sources) x
), raw_lines AS (
  SELECT COUNT(*) AS lines
  FROM "ssot__SalesOrder__dlm" so
  JOIN "ssot__SalesOrderProduct__dlm" li ON {{order_line_identity_predicate}}
  WHERE so."ssot__SalesStoreId__c" = {{store_id_literal}}
    AND {{order_source_predicate}} AND {{line_source_predicate}}
    AND NOT ({{line_shipping_product_predicate}})
    AND so."ssot__CreatedDate__c" >= {{scan_start_timestamp}}
    AND so."ssot__CreatedDate__c" < {{end_timestamp}}
), matched_orders AS (
  SELECT COUNT(*) AS orders
  FROM "ssot__SalesOrder__dlm" so
  JOIN {{sales_transform_table}} t
    ON t."ssot__Id__c" = so."ssot__Id__c" AND t."KQ_Id__c" IS NOT DISTINCT FROM so."KQ_Id__c"
  WHERE so."ssot__SalesStoreId__c" = {{store_id_literal}} AND {{order_source_predicate}}
    AND so."ssot__CreatedDate__c" >= {{scan_start_timestamp}}
    AND so."ssot__CreatedDate__c" < {{end_timestamp}}
    AND t."ssot__WebStoreId__c" = {{store_id_literal}} AND {{transform_source_predicate}}
    AND t."ssot__OrderRank__c" = 1
    AND t."ssot__CreatedDate__c" = so."ssot__CreatedDate__c"
    AND t."ssot__BillToAccountId__c" IS NOT DISTINCT FROM so."ssot__BillToAccountId__c"
    AND t.{{order_amount_field}} IS NOT DISTINCT FROM so.{{order_amount_field}}
), matched_lines AS (
  SELECT COUNT(*) AS lines
  FROM "ssot__SalesOrder__dlm" so
  JOIN "ssot__SalesOrderProduct__dlm" li ON {{order_line_identity_predicate}}
  JOIN {{sales_transform_table}} t
    ON t."ssot__Sal_Id__c" = li."ssot__Id__c" AND t."KQ_Sal_Id__c" IS NOT DISTINCT FROM li."KQ_Id__c"
    AND t."ssot__Id__c" = so."ssot__Id__c" AND t."KQ_Id__c" IS NOT DISTINCT FROM so."KQ_Id__c"
  WHERE so."ssot__SalesStoreId__c" = {{store_id_literal}}
    AND {{order_source_predicate}} AND {{line_source_predicate}}
    AND NOT ({{line_shipping_product_predicate}})
    AND so."ssot__CreatedDate__c" >= {{scan_start_timestamp}}
    AND so."ssot__CreatedDate__c" < {{end_timestamp}}
    AND t."ssot__WebStoreId__c" = {{store_id_literal}} AND {{transform_source_predicate}}
    AND t."ssot__ProductOrderRank__c" = 1
    AND t."ssot__ProductID__c" IS NOT DISTINCT FROM li."ssot__ProductId__c"
    AND t."KQ_Sal_ProductId__c" IS NOT DISTINCT FROM li."KQ_ProductId__c"
    AND t."ssot__Sal_OrderedQuantity__c" IS NOT DISTINCT FROM li."ssot__OrderedQuantity__c"
    AND t."ssot__Sal_UnitPriceAmount__c" IS NOT DISTINCT FROM li."ssot__UnitPriceAmount__c"
)
SELECT t.orders AS transform_orders, r.orders AS raw_orders,
  t.lines AS transform_lines, rl.lines AS raw_lines,
  mo.orders AS matched_orders, ml.lines AS matched_lines,
  t.last_order_at AS transform_last_order_at, r.last_order_at AS raw_last_order_at,
  sl.first_order_at AS store_first_order_at, sl.last_order_at AS store_last_order_at,
  src.*,
  CASE WHEN t.orders = r.orders AND t.order_rank_rows = t.orders
    AND t.lines = rl.lines AND t.line_rank_rows = t.lines
    AND mo.orders = r.orders AND ml.lines = rl.lines
    AND (t.last_order_at = r.last_order_at OR r.orders = 0)
    THEN 'transform' ELSE 'raw' END AS sales_source
FROM transform t CROSS JOIN raw_orders r CROSS JOIN raw_lines rl
  CROSS JOIN matched_orders mo CROSS JOIN matched_lines ml CROSS JOIN store_latest sl
  CROSS JOIN sources src
```

## store_health_sources.sql

```sql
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
```

## fragments/order_headers.sql

```sql
SELECT t."ssot__Id__c" AS order_id, t."KQ_Id__c" AS order_key,
    t."ssot__BillToAccountId__c" AS account_id, CAST(NULL AS VARCHAR) AS account_key,
    t."ssot__CreatedDate__c" AS order_date,
    t.{{order_amount_field}} AS order_amount
  FROM {{sales_transform_table}} t
  WHERE t."ssot__WebStoreId__c" = {{store_id_literal}}
    AND t."ssot__OrderRank__c" = 1 AND {{transform_source_predicate}}
    AND t."ssot__CreatedDate__c" >= {{scan_start_timestamp}}
    AND t."ssot__CreatedDate__c" < {{end_timestamp}}
```

## fragments/order_lines.sql

```sql
SELECT t."ssot__Id__c" AS order_id, t."KQ_Id__c" AS order_key,
    t."ssot__CreatedDate__c" AS order_date,
    t."ssot__Sal_Id__c" AS line_id, t."KQ_Sal_Id__c" AS line_key,
    t."ssot__ProductID__c" AS product_id, t."KQ_Sal_ProductId__c" AS product_key,
    t."ssot__Sal_OrderedQuantity__c" AS units,
    {{line_amount_expression}} AS line_amount
  FROM {{sales_transform_table}} t
  WHERE t."ssot__WebStoreId__c" = {{store_id_literal}}
    AND t."ssot__ProductOrderRank__c" = 1 AND t."ssot__Sal_Id__c" IS NOT NULL
    AND {{transform_source_predicate}}
    AND t."ssot__CreatedDate__c" >= {{scan_start_timestamp}}
    AND t."ssot__CreatedDate__c" < {{end_timestamp}}
```

## fragments/raw_order_headers.sql

```sql
SELECT so."ssot__Id__c" AS order_id, so."KQ_Id__c" AS order_key,
    so."ssot__BillToAccountId__c" AS account_id, so."KQ_BillToAccountId__c" AS account_key,
    so."ssot__CreatedDate__c" AS order_date,
    so.{{order_amount_field}} AS order_amount
  FROM "ssot__SalesOrder__dlm" so
  WHERE so."ssot__SalesStoreId__c" = {{store_id_literal}}
    AND {{order_source_predicate}}
    AND so."ssot__CreatedDate__c" >= {{scan_start_timestamp}}
    AND so."ssot__CreatedDate__c" < {{end_timestamp}}
```

## fragments/raw_order_lines.sql

```sql
SELECT so."ssot__Id__c" AS order_id, so."KQ_Id__c" AS order_key,
    so."ssot__CreatedDate__c" AS order_date,
    li."ssot__Id__c" AS line_id, li."KQ_Id__c" AS line_key,
    li."ssot__ProductId__c" AS product_id, li."KQ_ProductId__c" AS product_key,
    li."ssot__OrderedQuantity__c" AS units,
    {{line_amount_expression}} AS line_amount
  FROM "ssot__SalesOrder__dlm" so
  JOIN "ssot__SalesOrderProduct__dlm" li ON {{order_line_identity_predicate}}
  WHERE so."ssot__SalesStoreId__c" = {{store_id_literal}}
    AND {{order_source_predicate}} AND {{line_source_predicate}}
    AND so."ssot__CreatedDate__c" >= {{scan_start_timestamp}}
    AND so."ssot__CreatedDate__c" < {{end_timestamp}}
```

## revenue_summary.sql

```sql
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
```

## store_revenue_trend.sql

```sql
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
```

## store_health_accounts.sql

```sql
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
```

## store_health_products.sql

```sql
-- Store health Product momentum, Returns and Inventory, one row over one order-lines scan.
-- scan_start_timestamp is the earlier of prior_start_timestamp and inactivity_cutoff_timestamp
-- (60 days before the sales as-of date); each area filters the lines to its own range.
-- Product momentum: the 10 top products by line sales in [prior_start, prior_end), and how
-- many held or grew in [current_start, end). Shipping-charge lines are left out, as in every
-- product list. The unique qualified product name only breaks ties. A product with prior lines
-- but unknown prior sales (unranked_products) could belong in the top 10, and a top product with
-- unknown window sales (unknown_current) can't be compared: either leaves the area without
-- evidence.
-- Returns, a row even with no returns: the IR-10 store unit return rate for the orders placed in
-- [current_start, end), returns created before the observation cutoff. It is
-- product_return_rate.sql's store total, which has no row when nothing was returned. Returns
-- join by order, as there, so every product on them counts.
-- Inventory: products with stock on hand at the store's inventory locations and how many had no
-- store sale since inactivity_cutoff_timestamp. Stock is each location/SKU's latest snapshot
-- before end_timestamp, live and on hand above 0, as in dead_stock_inventory.sql; a product
-- counts once across locations. location_literal_list comes only from the store inventory
-- location read; when that read leaves the locations unavailable it is CAST(NULL AS VARCHAR)
-- (Data 360 rejects an untyped NULL), so no snapshot matches. Unmapped SKUs are not
-- classified; tied latest snapshots and an empty snapshot set are reported, never scored.
-- unsold_catalog_products is the unsold products in the store's catalog, the stale-stock
-- promotion audience: catalog_product_predicate lists the catalog read's product IDs, as a
-- product outside the catalog can't be promoted in the store. unsold_catalog_product_names
-- names them for the stale-stock bullet, so the promotion drafts exactly those products; a
-- product without a name is counted but not named, and unnamed_unsold_catalog_products counts
-- those. When the catalog read leaves the catalog unavailable, catalog_product_predicate is
-- CAST(NULL AS BOOLEAN), so no product is known to be in or out of it and all three are NULL.
WITH lines AS (
  {{order_lines_cte_body}}
), agg AS (
  SELECT l.product_id, l.product_key,
    SUM(CASE WHEN order_date >= {{current_start_timestamp}} THEN 1 ELSE 0 END) AS current_lines,
    SUM(CASE WHEN order_date >= {{current_start_timestamp}} AND line_amount IS NOT NULL THEN 1 ELSE 0 END) AS current_amount_lines,
    SUM(CASE WHEN order_date >= {{current_start_timestamp}} THEN line_amount ELSE NULL END) AS current_known_amount,
    SUM(CASE WHEN order_date >= {{prior_start_timestamp}} AND order_date < {{prior_end_timestamp}} THEN 1 ELSE 0 END) AS prior_lines,
    SUM(CASE WHEN order_date >= {{prior_start_timestamp}} AND order_date < {{prior_end_timestamp}} AND line_amount IS NOT NULL THEN 1 ELSE 0 END) AS prior_amount_lines,
    SUM(CASE WHEN order_date >= {{prior_start_timestamp}} AND order_date < {{prior_end_timestamp}} THEN line_amount ELSE NULL END) AS prior_known_amount
  FROM lines l
  WHERE NOT ({{sales_shipping_product_predicate}})
  GROUP BY l.product_id, l.product_key
), metrics AS (
  SELECT *,
    CASE WHEN current_lines = 0 THEN 0 WHEN current_lines = current_amount_lines THEN current_known_amount ELSE NULL END AS current_revenue,
    CASE WHEN prior_lines = 0 THEN 0 WHEN prior_lines = prior_amount_lines THEN prior_known_amount ELSE NULL END AS prior_revenue
  FROM agg
), ranked AS (
  SELECT s.*, ROW_NUMBER() OVER (ORDER BY s.prior_revenue DESC,
      LOWER(p."ssot__Name__c") ASC NULLS LAST, s.product_id, s.product_key) AS prior_rank
  FROM metrics s
  LEFT JOIN (SELECT g."ssot__Id__c", g."KQ_Id__c", MIN(g."ssot__Name__c") AS "ssot__Name__c"
      FROM "ssot__GoodsProduct__dlm" g GROUP BY g."ssot__Id__c", g."KQ_Id__c") p
    ON {{sales_product_identity_predicate}}
  WHERE s.prior_revenue > 0
), momentum AS (
  SELECT COUNT(*) AS top_products,
    COUNT(CASE WHEN current_revenue >= prior_revenue THEN 1 END) AS held_or_grew,
    COUNT(CASE WHEN current_revenue < prior_revenue THEN 1 END) AS sold_less,
    COUNT(CASE WHEN current_revenue IS NULL THEN 1 END) AS unknown_current,
    (SELECT COUNT(*) FROM metrics WHERE prior_lines > 0 AND prior_revenue IS NULL) AS unranked_products
  FROM ranked
  WHERE prior_rank <= 10
), window_lines AS (
  SELECT * FROM lines WHERE order_date >= {{current_start_timestamp}}
), cohort AS (
  SELECT order_id, order_key FROM window_lines GROUP BY order_id, order_key
), returns AS (
  SELECT ro."ssot__Id__c" AS return_id, ro."KQ_Id__c" AS return_key
  FROM "ssot__ReturnOrder__dlm" ro JOIN cohort o ON {{return_order_identity_predicate}}
  WHERE {{return_source_predicate}}
    AND ro."ssot__CreatedDate__c" < {{observation_cutoff_timestamp}}
), returned AS (
  SELECT rp."ssot__ReturnedQuantityCount__c" AS units
  FROM returns r JOIN "ssot__ReturnOrderProduct__dlm" rp ON {{return_line_identity_predicate}}
  WHERE {{return_line_source_predicate}}
), totals AS (
  SELECT o.ordered_lines, o.ordered_units, r.return_lines, r.returned_units
  FROM (SELECT COUNT(*) AS ordered_lines,
          CASE WHEN COUNT(*) = 0 THEN 0 WHEN COUNT(units) = COUNT(*) THEN SUM(units) END AS ordered_units
        FROM window_lines) o
  CROSS JOIN (SELECT COUNT(*) AS return_lines,
          CASE WHEN COUNT(*) = 0 THEN 0 WHEN COUNT(units) = COUNT(*) THEN SUM(units) END AS returned_units
        FROM returned) r
), return_rate AS (
  SELECT ordered_lines, ordered_units, return_lines, returned_units,
    CASE WHEN ordered_units > 0 THEN 100.0 * returned_units / ordered_units END AS return_rate_percent
  FROM totals
), inventory_history AS (
  SELECT inv."ssot__ExternalLocationIdentifier__c" AS location_id,
    inv."ssot__SKUNumber__c" AS sku, inv."ssot__ChangeDateTime__c" AS snapshot_at,
    inv."ssot__OnHandQuantity__c" AS on_hand,
    CASE WHEN {{inventory_not_deleted_predicate}} THEN 1 ELSE 0 END AS is_live,
    COUNT(*) OVER (PARTITION BY inv."ssot__ExternalLocationIdentifier__c", inv."ssot__SKUNumber__c",
      inv."ssot__ChangeDateTime__c") AS tied_rows,
    ROW_NUMBER() OVER (PARTITION BY inv."ssot__ExternalLocationIdentifier__c", inv."ssot__SKUNumber__c"
      ORDER BY inv."ssot__ChangeDateTime__c" DESC) AS snapshot_rank
  FROM "ssot__LocationProductInventoryChange__dlm" inv
  WHERE {{inventory_source_predicate}}
    AND inv."ssot__ExternalLocationIdentifier__c" IN ({{location_literal_list}})
    AND inv."ssot__ChangeDateTime__c" < {{end_timestamp}}
), latest AS (
  SELECT * FROM inventory_history WHERE snapshot_rank = 1
), sales AS (
  SELECT product_id, product_key FROM lines
  WHERE order_date >= {{inactivity_cutoff_timestamp}}
  GROUP BY product_id, product_key
), stocked AS (
  SELECT i.snapshot_at, i.on_hand, p."ssot__Id__c" AS product_id, p."KQ_Id__c" AS product_key,
    p."ssot__Name__c" AS product_name,
    CASE WHEN s.product_id IS NULL THEN 0 ELSE 1 END AS has_sale
  FROM latest i
  LEFT JOIN "ssot__GoodsProduct__dlm" p ON {{inventory_product_identity_predicate}}
  LEFT JOIN sales s ON {{sales_product_identity_predicate}}
  WHERE i.is_live = 1 AND i.on_hand > 0
), products AS (
  SELECT product_id, product_key, MAX(has_sale) AS has_sale,
    MAX(CASE WHEN {{catalog_product_predicate}} THEN 1
      WHEN NOT ({{catalog_product_predicate}}) THEN 0 END) AS in_catalog,
    MIN(product_name) AS product_name,
    MIN(snapshot_at) AS first_snapshot_at, MAX(snapshot_at) AS last_snapshot_at
  FROM stocked WHERE product_id IS NOT NULL
  GROUP BY product_id, product_key
), inventory AS (
  SELECT p.stocked_products, p.unsold_products, p.unsold_catalog_products,
    p.unsold_catalog_product_names, p.unnamed_unsold_catalog_products,
    p.first_unsold_snapshot_at, p.last_unsold_snapshot_at,
    u.unmapped_rows, u.unmapped_on_hand, l.snapshot_rows, l.tied_latest, l.latest_snapshot_at
  FROM (SELECT COUNT(*) AS stocked_products,
          COUNT(CASE WHEN has_sale = 0 THEN 1 END) AS unsold_products,
          CASE WHEN COUNT(in_catalog) = COUNT(*) THEN
            COUNT(CASE WHEN has_sale = 0 AND in_catalog = 1 THEN 1 END) END
            AS unsold_catalog_products,
          CASE WHEN COUNT(in_catalog) = COUNT(*) THEN
            COUNT(CASE WHEN has_sale = 0 AND in_catalog = 1 AND product_name IS NULL THEN 1 END)
            END AS unnamed_unsold_catalog_products,
          string_agg(CASE WHEN has_sale = 0 AND in_catalog = 1 THEN product_name END, ', '
            ORDER BY product_name) AS unsold_catalog_product_names,
          MIN(CASE WHEN has_sale = 0 THEN first_snapshot_at END) AS first_unsold_snapshot_at,
          MAX(CASE WHEN has_sale = 0 THEN last_snapshot_at END) AS last_unsold_snapshot_at
        FROM products) p
  CROSS JOIN (SELECT COUNT(*) AS unmapped_rows, SUM(on_hand) AS unmapped_on_hand
        FROM stocked WHERE product_id IS NULL) u
  CROSS JOIN (SELECT COUNT(*) AS snapshot_rows,
          COUNT(CASE WHEN tied_rows > 1 THEN 1 END) AS tied_latest,
          MAX(snapshot_at) AS latest_snapshot_at
        FROM latest) l
)
SELECT m.*, r.*, i.*,
  CASE WHEN top_products = 0 OR unknown_current > 0 OR unranked_products > 0 THEN NULL
    ELSE 100.0 * held_or_grew / top_products END AS momentum_score,
  CASE WHEN return_rate_percent IS NULL THEN NULL WHEN return_rate_percent >= 100 THEN 0
    ELSE 100 - return_rate_percent END AS returns_score,
  CASE WHEN snapshot_rows = 0 OR stocked_products = 0 OR tied_latest > 0 THEN NULL
    ELSE 100.0 * (stocked_products - unsold_products) / stocked_products END AS inventory_score
FROM momentum m CROSS JOIN return_rate r CROSS JOIN inventory i
-- momentum_score is held_or_grew / top_products × 100; NULL with no top products, or unknown
-- sales for a top product or a candidate. returns_score is 100 minus the rate, floored at 0;
-- NULL when the rate is (unknown units, or no units ordered). inventory_score is
-- (stocked_products - unsold_products) / stocked_products × 100; NULL with no snapshots, no
-- stocked products or tied latest snapshots.
```

## at_risk_accounts.sql

```sql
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
```

## stopped_products.sql

```sql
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
```

## account_monthly_sales.sql

```sql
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
```
