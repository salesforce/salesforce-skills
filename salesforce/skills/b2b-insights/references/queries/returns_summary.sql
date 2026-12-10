-- Recorded return-event volume and repayment; repayment is NOT proof of settled refund.
-- Return events use return.CreatedDate, not order date. No implicit order-cohort rate.
WITH store_orders AS (
  SELECT so."ssot__Id__c" AS order_id, so."KQ_Id__c" AS order_key
  FROM "ssot__SalesOrder__dlm" so
  WHERE so."ssot__SalesStoreId__c" = {{store_id_literal}} AND {{order_source_predicate}}
), returns AS (
  SELECT ro."ssot__Id__c" AS return_id, ro."KQ_Id__c" AS return_key
  FROM "ssot__ReturnOrder__dlm" ro JOIN store_orders o ON {{return_order_identity_predicate}}
  WHERE {{return_source_predicate}}
    AND ro."ssot__CreatedDate__c" >= {{scan_start_timestamp}}
    AND ro."ssot__CreatedDate__c" < {{end_timestamp}}
), return_lines AS (
  SELECT r.return_id, r.return_key, rp."ssot__Id__c" AS line_id,
    rp."KQ_Id__c" AS line_key, rp."ssot__ReturnedQuantityCount__c" AS quantity,
    rp."ssot__RepaymentAmount__c" AS repayment, rp."ssot__TotalProductAmount__c" AS product_amount
  FROM returns r JOIN "ssot__ReturnOrderProduct__dlm" rp ON {{return_line_identity_predicate}}
  WHERE {{return_line_source_predicate}}
)
SELECT (SELECT COUNT(*) FROM returns) AS return_orders,
  (SELECT COUNT(*) FROM (SELECT return_id, return_key FROM return_lines GROUP BY return_id, return_key) covered) AS returns_with_lines,
  COUNT(*) AS return_lines, COUNT(quantity) AS quantity_lines, COUNT(repayment) AS repayment_lines,
  CASE WHEN COUNT(quantity) = COUNT(*) AND (SELECT COUNT(*) FROM returns) =
    (SELECT COUNT(*) FROM (SELECT return_id, return_key FROM return_lines GROUP BY return_id, return_key) covered)
    THEN SUM(quantity) ELSE NULL END AS returned_units,
  CASE WHEN COUNT(repayment) = COUNT(*) AND (SELECT COUNT(*) FROM returns) =
    (SELECT COUNT(*) FROM (SELECT return_id, return_key FROM return_lines GROUP BY return_id, return_key) covered)
    THEN SUM(repayment) ELSE NULL END AS recorded_repayment,
  -- Pre-tax line product amount, the basis of gross product sales; complete or NULL.
  CASE WHEN COUNT(product_amount) = COUNT(*) AND (SELECT COUNT(*) FROM returns) =
    (SELECT COUNT(*) FROM (SELECT return_id, return_key FROM return_lines GROUP BY return_id, return_key) covered)
    THEN SUM(product_amount) ELSE NULL END AS returned_product_amount,
  -- The as-of date: the store's latest return created, with no window bound.
  (SELECT MAX(ro."ssot__CreatedDate__c") FROM "ssot__ReturnOrder__dlm" ro
    JOIN store_orders o ON {{return_order_identity_predicate}}
    WHERE {{return_source_predicate}}) AS store_last_return_at
FROM return_lines
-- Add reason/month/qualified-product grouping using these same joins; retain separate header coverage.
-- Reason candidate: the line's rp."ssot__ReturnReasonCode__c" (NULL is `Reason not recorded`).
-- For a return rate explicitly define compatible sold/returned units or distinct original-order cohort.
-- Order-cohort candidate: ro."ssot__SalesOrderId__c" to the store order's "ssot__Id__c".
