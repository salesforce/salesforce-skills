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
