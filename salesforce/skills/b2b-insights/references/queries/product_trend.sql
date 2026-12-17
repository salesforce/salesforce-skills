-- Product trend; optional product/category restriction must be a validated identity/semi-join.
-- Do not inner-join names or sum header amounts for product/category revenue.
WITH lines AS (
  {{order_lines_cte_body}}
)
SELECT date_trunc({{bucket_unit_literal}}, order_date AT TIME ZONE {{report_timezone_literal}}) AS bucket,
  COUNT(*) AS lines, COUNT(line_amount) AS amount_lines, COUNT(units) AS quantity_lines,
  CASE WHEN COUNT(line_amount) = COUNT(*) THEN SUM(line_amount) ELSE NULL END AS line_revenue,
  CASE WHEN COUNT(units) = COUNT(*) THEN SUM(units) ELSE NULL END AS units
FROM lines
WHERE {{validated_product_membership_predicate}}
GROUP BY date_trunc({{bucket_unit_literal}}, order_date AT TIME ZONE {{report_timezone_literal}})
ORDER BY bucket
