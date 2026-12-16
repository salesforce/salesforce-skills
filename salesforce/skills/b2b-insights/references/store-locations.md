## Store inventory location read

Data 360 records inventory by location and has no store-to-location link. A store's
inventory locations come from its inventory source in Salesforce CRM: one more CRM read
insights makes outside Data 360, beside the [currency checks](currency.md) and the
[contact login read](contact-logins.md). It scopes which stock counts as the store's; it
retrieves no stock, and the stock itself stays Data 360 inventory evidence.

1. After the store is confirmed, read its inventory source:

   ```
   dispatch_readonly(method: "GET",
            url: "/services/data/<apiVersion>/query",
            queryParams: {
              "q": "SELECT LocationSourceId, LocationSource.Type FROM WebStoreInventorySource WHERE WebStoreId = '<store ID>' LIMIT 10"
            })
   ```

   `<store ID>` is the confirmed store's Data 360 `ssot__SalesStoreId__c`, which is the
   WebStore record Id, escaped as a SOQL string literal. Use every returned row whether or
   not it is enabled for storefront availability; the source names the store's stock
   either way.
2. Read each source's locations, with `<sourceId>` the row's `LocationSourceId`:
   - `LocationGroup`: `SELECT Location.Name, Location.ExternalReference FROM
     LocationGroupAssignment WHERE LocationGroupId = '<sourceId>' ORDER BY Location.Name
     LIMIT 200`
   - `Location`: `SELECT Name, ExternalReference FROM Location WHERE Id = '<sourceId>'`

   Send these the same way as step 1. Send only these read-only SELECTs; no other
   WebStore, location or inventory query is allowed by this reference.
3. Each location's `ExternalReference` is its Data 360 inventory identifier: the inventory
   anchors' `location_literal_list` is the store's distinct, nonempty values. A location
   with no `ExternalReference` can't be matched to Data 360 inventory; leave it out and
   add `<k> of <Store>'s inventory locations have no inventory identifier and aren't
   included.` to the Note.
4. No source row, no location with an `ExternalReference`, or an access error on any of
   these reads leaves the store's inventory unavailable: answer with the store-scoped
   inventory message in the
   [fixed output templates](response-contract.md#fixed-output-templates). Never infer a
   store's locations from a shared name, product/SKU, sales history or a merchant's
   confirmation of an internal code.
5. Reuse the locations only within that request, its child workflows and polls; refresh
   for a new request or a changed store.
