-- Stock on hand for the PP-4 product at the store's inventory locations: its SKUs' latest
-- snapshot per location before end_timestamp, live rows summed. A SKU shared with another
-- product, a NULL quantity or a tied latest snapshot is reported in the coverage fields, never
-- summed as 0. location_literal_list comes only from the store inventory location read.
WITH product_skus AS (
  SELECT DISTINCT p."ssot__ProductSKU__c" AS sku
  FROM "ssot__GoodsProduct__dlm" p
  WHERE ({{stock_product_predicate}}) AND p."ssot__ProductSKU__c" IS NOT NULL
), skus AS (
  SELECT s.sku, COUNT(*) AS sku_products
  FROM product_skus s
  JOIN "ssot__GoodsProduct__dlm" g ON g."ssot__ProductSKU__c" = s.sku
  GROUP BY s.sku
), snapshots AS (
  SELECT inv."ssot__ExternalLocationIdentifier__c" AS location_id,
    inv."ssot__SKUNumber__c" AS sku, inv."ssot__ChangeDateTime__c" AS snapshot_at,
    inv."ssot__OnHandQuantity__c" AS on_hand,
    CASE WHEN {{inventory_not_deleted_predicate}} THEN 1 ELSE 0 END AS is_live,
    COUNT(*) OVER (PARTITION BY inv."ssot__ExternalLocationIdentifier__c", inv."ssot__SKUNumber__c",
      inv."ssot__ChangeDateTime__c") AS tied_rows,
    ROW_NUMBER() OVER (PARTITION BY inv."ssot__ExternalLocationIdentifier__c", inv."ssot__SKUNumber__c"
      ORDER BY inv."ssot__ChangeDateTime__c" DESC) AS snapshot_rank
  FROM "ssot__LocationProductInventoryChange__dlm" inv
  JOIN skus k ON inv."ssot__SKUNumber__c" = k.sku
  WHERE {{inventory_source_predicate}}
    AND inv."ssot__ExternalLocationIdentifier__c" IN ({{location_literal_list}})
    AND inv."ssot__ChangeDateTime__c" < {{end_timestamp}}
), latest AS (
  SELECT COUNT(*) AS snapshot_count,
    SUM(CASE WHEN is_live = 1 THEN 1 ELSE 0 END) AS live_count,
    SUM(CASE WHEN is_live = 1 AND on_hand IS NULL THEN 1 ELSE 0 END) AS unknown_quantity_count,
    MAX(tied_rows) AS max_tied_rows,
    SUM(CASE WHEN is_live = 1 THEN on_hand END) AS on_hand,
    MAX(snapshot_at) AS latest_snapshot_at
  FROM snapshots
  WHERE snapshot_rank = 1
)
SELECT k.sku_count, k.max_sku_products, l.*
FROM (SELECT COUNT(*) AS sku_count, MAX(sku_products) AS max_sku_products FROM skus) k
CROSS JOIN latest l
