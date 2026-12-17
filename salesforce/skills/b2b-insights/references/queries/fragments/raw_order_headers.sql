  SELECT so."ssot__Id__c" AS order_id, so."KQ_Id__c" AS order_key,
    so."ssot__BillToAccountId__c" AS account_id, so."KQ_BillToAccountId__c" AS account_key,
    so."ssot__CreatedDate__c" AS order_date,
    so.{{order_amount_field}} AS order_amount
  FROM "ssot__SalesOrder__dlm" so
  WHERE so."ssot__SalesStoreId__c" = {{store_id_literal}}
    AND {{order_source_predicate}}
    AND so."ssot__CreatedDate__c" >= {{scan_start_timestamp}}
    AND so."ssot__CreatedDate__c" < {{end_timestamp}}
