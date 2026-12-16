  SELECT t."ssot__Id__c" AS order_id, t."KQ_Id__c" AS order_key,
    t."ssot__BillToAccountId__c" AS account_id, CAST(NULL AS VARCHAR) AS account_key,
    t."ssot__CreatedDate__c" AS order_date,
    t.{{order_amount_field}} AS order_amount
  FROM {{sales_transform_table}} t
  WHERE t."ssot__WebStoreId__c" = {{store_id_literal}}
    AND t."ssot__OrderRank__c" = 1 AND {{transform_source_predicate}}
    AND t."ssot__CreatedDate__c" >= {{scan_start_timestamp}}
    AND t."ssot__CreatedDate__c" < {{end_timestamp}}
