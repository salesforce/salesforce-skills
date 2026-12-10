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
