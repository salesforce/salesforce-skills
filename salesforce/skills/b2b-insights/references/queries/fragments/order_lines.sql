  SELECT t."ssot__Id__c" AS order_id, t."KQ_Id__c" AS order_key,
    t."ssot__CreatedDate__c" AS order_date,
    t."ssot__Sal_Id__c" AS line_id, t."KQ_Sal_Id__c" AS line_key,
    t."ssot__ProductID__c" AS product_id, t."KQ_Sal_ProductId__c" AS product_key,
    t."ssot__Sal_OrderedQuantity__c" AS units,
    {{line_amount_expression}} AS line_amount
  FROM {{sales_transform_table}} t
  WHERE t."ssot__WebStoreId__c" = {{store_id_literal}}
    AND t."ssot__ProductOrderRank__c" = 1 AND t."ssot__Sal_Id__c" IS NOT NULL
    AND {{transform_source_predicate}}
    AND t."ssot__CreatedDate__c" >= {{scan_start_timestamp}}
    AND t."ssot__CreatedDate__c" < {{end_timestamp}}
