-- Historical Data Cloud fulfillment events, NOT live OMS pipeline/current delivery proof.
-- Group status and category separately; CLOSED alone does not imply delivered.
WITH orders AS (
  {{order_headers_cte_body}}
), fulfillment AS (
  SELECT fo."ssot__Id__c" AS fulfillment_id, fo."KQ_Id__c" AS fulfillment_key,
    fo."ssot__FulfillmentStatus__c" AS status,
    fo."ssot__FulfillmentStatusCategory__c" AS status_category,
    fo."ssot__GrandTotalAmount__c" AS amount
  FROM orders o JOIN "ssot__FulfillmentOrder__dlm" fo ON {{fulfillment_order_identity_predicate}}
  WHERE {{fulfillment_source_predicate}}
)
SELECT status, status_category, COUNT(*) AS fulfillment_count,
  COUNT(amount) AS fulfillments_with_amount,
  CASE WHEN COUNT(amount) = COUNT(*) THEN SUM(amount) ELSE NULL END AS fulfillment_value
FROM fulfillment GROUP BY status, status_category ORDER BY fulfillment_count DESC, status, status_category
-- This anchor scopes by ORDER placement period. Use verified fo.CreatedDate bounds for event-period requests.
-- Verify fulfillment qualified uniqueness before using COUNT(*); do not substitute item counts for units.
