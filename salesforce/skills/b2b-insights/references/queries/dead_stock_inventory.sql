-- Location-scoped inventory; DO NOT call it store stock without verified store-location linkage.
-- Raw inventory contains external location + SKU; prove unique SKU->qualified product mapping first.
-- Explicitly selected locations need no store attribution; store-owned scope needs proven linkage.
-- Store filters below scope sales history only. Label stock locations and sales store separately.
-- Approved locations/sku mapping include no-observed-sales products, not only historical sales products.
WITH inventory_history AS (
  SELECT inv."ssot__ExternalLocationIdentifier__c" AS location_id,
    inv."ssot__SKUNumber__c" AS sku, inv."ssot__ChangeDateTime__c" AS snapshot_at,
    inv."ssot__OnHandQuantity__c" AS on_hand, inv."ssot__AvailableToOrderQuantity__c" AS available,
    CASE WHEN {{inventory_not_deleted_predicate}} THEN 1 ELSE 0 END AS is_live,
    ROW_NUMBER() OVER (PARTITION BY inv."ssot__ExternalLocationIdentifier__c", inv."ssot__SKUNumber__c"
      ORDER BY inv."ssot__ChangeDateTime__c" DESC) AS snapshot_rank
  FROM "ssot__LocationProductInventoryChange__dlm" inv
  WHERE {{inventory_source_predicate}}
    AND inv."ssot__ExternalLocationIdentifier__c" IN ({{location_literal_list}})
    AND inv."ssot__ChangeDateTime__c" < {{end_timestamp}}
), lines AS (
  {{order_lines_cte_body}}
), sales AS (
  SELECT product_id, product_key, MAX(order_date) AS last_sale_date
  FROM lines GROUP BY product_id, product_key
), candidates AS (
  SELECT p."ssot__Id__c" AS product_id, p."KQ_Id__c" AS product_key,
    p."ssot__Name__c" AS product_name, i.location_id, i.sku, i.snapshot_at,
    i.on_hand, i.available, s.last_sale_date,
    CASE WHEN p."ssot__Id__c" IS NULL THEN 'Unresolved product; inactivity unavailable'
      WHEN s.last_sale_date IS NULL THEN 'No sales observed in covered history'
      ELSE 'Inactive under agreed cutoff' END AS inactivity_evidence,
    CASE WHEN p."ssot__Id__c" IS NULL THEN 3 WHEN s.last_sale_date IS NULL THEN 2 ELSE 1 END AS evidence_group
  FROM inventory_history i
  LEFT JOIN "ssot__GoodsProduct__dlm" p ON {{inventory_product_identity_predicate}}
  LEFT JOIN sales s ON {{sales_product_identity_predicate}}
  WHERE i.snapshot_rank = 1 AND i.is_live = 1 AND i.on_hand > 0
    AND (s.last_sale_date IS NULL OR s.last_sale_date < {{inactivity_cutoff_timestamp}})
), ranked AS (
  SELECT *, COUNT(*) OVER (PARTITION BY evidence_group) AS group_rows,
    SUM(on_hand) OVER (PARTITION BY evidence_group) AS group_on_hand,
    ROW_NUMBER() OVER (PARTITION BY evidence_group
      ORDER BY last_sale_date ASC, on_hand DESC, location_id, sku) AS group_rank
  FROM candidates
)
SELECT * FROM ranked
WHERE group_rank <= CASE WHEN evidence_group = 3 THEN 1 ELSE {{limit_integer}} END
ORDER BY evidence_group, group_rank
-- limit_integer applies per group: confirmed inactive (1), no sales observed (2).
-- Unresolved (3) returns one row; its group_rows and group_on_hand carry the coverage.
-- group_rows and group_on_hand give each group's full size for truncation and coverage notes.
-- Check tied latest timestamps/conflicting quantities before ranking; do not arbitrarily choose a tie.
-- For a mapped SKU with verified complete history, NULL last_sale means no sales observed, not never sold ever.
-- Missing product/name stays visible as an unresolved inventory row; do not invent zeros or names.
