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
