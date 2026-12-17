# Data Cloud schema and source-profile contract

Use live DMO metadata in the connection data context to resolve tables, fields, types, relationship
key qualifiers and primary keys. The catalog below is a construction guide, not authority for
an org's installed transform or data. Load the relevant rows only.

| Source | Grain and measure |
|---|---|
| `ssot__SalesOrder__dlm` | Qualified order header. `ssot__SalesStoreId__c` is store ID; `ssot__CreatedDate__c` is order placement. Gross product sales = verified `ssot__TotalProductAmount__c`; grand total = `ssot__GrandTotalAmount__c`. These are different metrics. |
| `ssot__SalesOrderProduct__dlm` | Qualified line; SalesOrderId relates to header, ProductId to GoodsProduct. Confirm KQ_SalesOrderId and KQ_ProductId against target KQ_Id. `ssot__OrderedQuantity__c` and `ssot__UnitPriceAmount__c` (there is no `ssot__UnitPrice__c`) support gross line selling amount when source semantics agree. Other amount fields require their own definition. |
| `ssot__Account__dlm` | Qualified account dimension: name `ssot__Name__c`, industry `ssot__PrimaryIndustry__c` (there is no `ssot__Industry__c`; an empty or NULL value is no industry recorded). Orders link to accounts through SalesOrder BillToAccountId (qualifier KQ_BillToAccountId); when the qualifier is unpopulated: require proven unique same-source account mapping, never an unconstrained cross-source join. |
| `ssot__GoodsProduct__dlm` | Qualified product, Name and ProductSKU; a SKU must map uniquely within the selected source for inventory enrichment. |
| `ssot__WebStore__dlm` | Qualified store dimension; resolve the Data Cloud store universe. Preserve its source-qualified identity. |
| `ssot__FulfillmentOrder__dlm` | Qualified fulfillment, qualified SalesOrder relationship; Status and StatusCategory differ. GrandTotal is fulfillment value, not store revenue. |
| `ssot__ReturnOrder__dlm` | Qualified return header and SalesOrder relationship; CreatedDate is return-event time. |
| `ssot__ReturnOrderProduct__dlm` | Qualified return line, ReturnOrder and Product relationships; ReturnedQuantityCount and RepaymentAmount are recorded measures, not proof of settled refund. |
| `ssot__LocationProductInventoryChange__dlm` | Raw inventory change: external location, SKU, timestamp and quantities. Validate snapshot/tombstone semantics, source-qualified keys, timestamp ties and SKU mapping. |
| `LocationInventoryChangeDMO__dlm` | Derived inventory; do not assume product/location enrichment, latest rank, or average-rate semantics are populated/correct. Prefer verified raw timestamp selection for the anchor. |
| `SalesOrderCategoryAddressDMO__dlm` | Default order and line sales source ([source selection](sql-patterns.md#sales-source-selection)). One row per line before category/address expansion; `ssot__OrderRank__c = 1` gives one row per order and `ssot__ProductOrderRank__c = 1` one row per line. Header fields keep raw names (`ssot__Id__c`, `ssot__CreatedDate__c`, `ssot__TotalProductAmount__c`, `ssot__BillToAccountId__c`); line fields carry the `ssot__Sal_` prefix, product is `ssot__ProductID__c` and store is `ssot__WebStoreId__c`. No order number. Resolve the installed output name (may have suffix). TotalPriceAmount, ProductAmount, CustomerAveragePurchase, LastPurchasedDate and CustomerBehaviour do not mean what their names suggest; read [transform meanings](data-transforms.md) before using them. |

## Store filter

The transform fragments use
`SalesOrderCategoryAddressDMO__dlm.ssot__WebStoreId__c = {{store_id_literal}}`; the raw
fallback and returns anchors use
`ssot__SalesOrder__dlm.ssot__SalesStoreId__c = {{store_id_literal}}`. Both hold the same
Data Cloud store ID.
Resolve the merchant-confirmed name, or a merchant-supplied store ID matched exactly to
the grounded WebStore dimension's ID, and bind its Data Cloud ID with the applicable
source/key qualifiers. Do not compare the raw order field to a display name or an unverified external identity.
Products, accounts, segments, fulfillments and returns inherit scope through
validated joins to those filtered orders. Inventory filters explicitly selected,
source-qualified locations; store attribution additionally needs evidenced
store-location linkage. A store-filtered sales join can support selected-location
product inactivity against that store's history, but does not establish inventory
ownership or supply. Never broaden stock to all locations merely because sales are
store-filtered.

An installed transform can also expose a store name under `ssot__SalesStoreId__c` in
`SalesOrderCategoryAddressDMO__dlm`. Never filter the transform on that field; raw ID and
derived name semantics are not interchangeable.

## Identity context

Data source and key qualifiers form identity context. Describe which are present; do not guess
qualifier values, equate NULL across unrelated sources or concatenate keys without a reversible
encoding. Prove uniqueness using grouped (ID, qualifier/source) columns before counting rows.
Monetary denomination comes from the currency contract, not NUMBER field type alone.
