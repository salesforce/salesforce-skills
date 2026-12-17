-- Category sales ranking over the current period's lines. A line's rank-1 transform row carries
-- only its product's primary category (ssot__ProdCategoryId__c, name ssot__Name__c); its other
-- categories sit on rows ranked above 1. So categories come from the transform's distinct
-- (line, category) pairs, joined back to each line once: a line counts once per category, and a
-- line in two categories counts in both, so category amounts overlap. category_overlap is true
-- when any shown line sits in more than one category. Lines with no category row are omitted.
WITH lines AS (
  {{order_lines_cte_body}}
), line_categories AS (
  SELECT DISTINCT t."ssot__Sal_Id__c" AS line_id, t."KQ_Sal_Id__c" AS line_key,
    t."ssot__ProdCategoryId__c" AS category_id, t."ssot__Name__c" AS category_name
  FROM {{sales_transform_table}} t
  WHERE t."ssot__WebStoreId__c" = {{store_id_literal}}
    AND t."ssot__Sal_Id__c" IS NOT NULL AND t."ssot__ProdCategoryId__c" IS NOT NULL
    AND {{transform_source_predicate}}
    AND t."ssot__CreatedDate__c" >= {{current_start_timestamp}}
    AND t."ssot__CreatedDate__c" < {{end_timestamp}}
), categorized AS (
  SELECT l.line_amount, l.units, lc.category_id, lc.category_name,
    COUNT(*) OVER (PARTITION BY l.line_id, l.line_key) AS line_category_count
  FROM lines l
  JOIN line_categories lc ON lc.line_id = l.line_id AND lc.line_key IS NOT DISTINCT FROM l.line_key
  WHERE l.order_date >= {{current_start_timestamp}}
)
SELECT category_id, MIN(category_name) AS category_name,
  COUNT(*) AS lines, COUNT(line_amount) AS amount_lines, COUNT(units) AS quantity_lines,
  CASE WHEN COUNT(line_amount) = COUNT(*) THEN SUM(line_amount) ELSE NULL END AS current_revenue,
  CASE WHEN COUNT(units) = COUNT(*) THEN SUM(units) ELSE NULL END AS current_units,
  MAX(MAX(line_category_count)) OVER () > 1 AS category_overlap
FROM categorized
GROUP BY category_id
ORDER BY {{ranking_identifier}} DESC NULLS LAST, LOWER(MIN(category_name)) ASC NULLS LAST, category_id
LIMIT {{limit_integer}}
