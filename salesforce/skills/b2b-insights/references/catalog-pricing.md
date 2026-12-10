## Store catalog and pricing read

Data 360 has no catalog or price book records. The dashboard's Pricing coverage and
Catalog completeness areas come from the store's catalog in Salesforce CRM: one more CRM
read insights makes outside Data 360, beside the [currency checks](currency.md), the
[store inventory location read](store-locations.md) and the
[contact login read](contact-logins.md). It counts products and lists the catalog's product
IDs, which limit the dashboard's stale-stock promotion to products the store sells; it
retrieves no prices, names or descriptions, and never enriches another answer.

1. After the store is confirmed, read its catalog and active price books:

   ```
   dispatch_readonly(method: "GET",
            url: "/services/data/<apiVersion>/query",
            queryParams: {
              "q": "SELECT ProductCatalogId FROM WebStoreCatalog WHERE SalesStoreId = '<store ID>' LIMIT 1"
            })
   ```

   Then the same way, `SELECT Pricebook2Id FROM WebStorePricebook WHERE WebStoreId =
   '<store ID>' AND IsActive = true LIMIT 50`. `<store ID>` is the confirmed store's
   Data 360 `ssot__SalesStoreId__c`, which is the WebStore record Id, escaped as a SOQL
   string literal.
2. Count the store's active catalog products, with `<catalog ID>` the returned
   `ProductCatalogId`; each count is the response's `totalSize`:
   - Catalog products: `SELECT Id FROM Product2 WHERE IsActive = true AND Id IN
     (SELECT ProductId FROM ProductCategoryProduct WHERE ProductCategory.CatalogId =
     '<catalog ID>')`; its `Id` values, every page through `nextRecordsUrl`, are the
     catalog product IDs.
   - Priced: the catalog products query as `SELECT COUNT()` with `AND Id IN (SELECT
     Product2Id FROM PricebookEntry WHERE Pricebook2Id IN (<price book IDs>) AND IsActive =
     true)`, `<price book IDs>` the escaped step 1 `Pricebook2Id` values.
   - Complete: the same count with `AND Description != null AND Id IN (SELECT ProductId
     FROM ProductMedia WHERE ElectronicMediaGroup.UsageType IN
     ('Standard', 'Listing'))`, a description and a product detail or listing image.

   Send these the same way as step 1. Send only these read-only SELECTs; no other
   catalog, product, price or media query is allowed by this reference.
3. Pricing coverage is priced ÷ catalog products × 100, and Catalog completeness is
   complete ÷ catalog products × 100. With no active price book every catalog product
   is unpriced. A product in several categories counts once.
4. No catalog row, no active catalog product, or an access error on any of these reads
   leaves both areas Unavailable; an error on only the priced or complete count leaves
   only that area Unavailable. Never infer a store's catalog from sales history or
   another store's catalog.
5. These are live counts as of today, not Data 360 evidence: reuse them only within that
   request, its child workflows and polls; refresh for a new request or a changed store.
