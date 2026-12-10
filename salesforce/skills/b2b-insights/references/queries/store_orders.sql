-- Store question list: every Data Cloud store with its type, description and the number of
-- its raw orders created this quarter. Read-only discovery for the store question, run before
-- any store is confirmed; the counts help the merchant choose and are never an insight.
-- A store with no orders in the quarter keeps its row with 0. Orders are counted once per
-- (ID, qualifier) pair by first row per partition, so a qualified duplicate is not merged.
WITH quarter_orders AS (
  SELECT so."ssot__SalesStoreId__c" AS store_id,
    ROW_NUMBER() OVER (PARTITION BY so."ssot__Id__c", so."KQ_Id__c"
      ORDER BY so."ssot__CreatedDate__c") AS order_row
  FROM "ssot__SalesOrder__dlm" so
  WHERE so."ssot__CreatedDate__c" >= {{quarter_start_timestamp}}
    AND so."ssot__CreatedDate__c" < {{end_timestamp}}
)
SELECT w."ssot__Id__c" AS store_id, w."KQ_Id__c" AS store_key, w."ssot__Name__c" AS store_name,
  w."ssot__WebStoreType__c" AS store_type, w."ssot__Description__c" AS store_description,
  COUNT(q.store_id) AS quarter_orders
FROM "ssot__WebStore__dlm" w
LEFT JOIN quarter_orders q ON q.store_id = w."ssot__Id__c" AND q.order_row = 1
GROUP BY w."ssot__Id__c", w."KQ_Id__c", w."ssot__Name__c", w."ssot__WebStoreType__c",
  w."ssot__Description__c"
ORDER BY quarter_orders DESC, store_name
