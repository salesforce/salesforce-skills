## Store status read

Data 360 records no store status. Whether a store's site is live comes from Salesforce CRM:
one more CRM read insights makes outside Data 360, beside the [currency checks](currency.md)
and the [store inventory location read](store-locations.md). It labels the store question
only; it is never an insight and never filters the store list.

1. After the [store list](queries/store_orders.sql) returns, read every listed store's site
   status in one query:

   ```
   dispatch_readonly(method: "GET",
            url: "/services/data/<apiVersion>/query",
            queryParams: {
              "q": "SELECT WebStoreId, Network.Status FROM WebStoreNetwork WHERE WebStoreId IN ('<store ID>', ...) LIMIT 200"
            })
   ```

   Each `<store ID>` is a listed row's `store_id`, which is the WebStore record Id, escaped
   as a SOQL string literal. Send only this read-only SELECT.
2. A store is live when any of its rows has `Network.Status` `Live`. Otherwise its status is
   `Under construction` (`UnderConstruction`), `Down for maintenance`
   (`DownForMaintenance`), or `No site` when it has no row; with rows of both, use
   `Down for maintenance`.
3. An access error leaves every store's status unknown: list the stores without a status
   and count them as `<N> stores` (`1 store`), never as live.
