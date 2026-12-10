# Transform interpretation for direct queries

Read this only when a query depends on a derived DMO or its precomputed measures. Discover the
installed transform definition and output DMO in the connection data context. Do not run, modify or
create transforms as part of insights. Scheduled transform output is historical data.

For standard Scom definitions, the verified expressions are:

| Field | Expression / partition | Implication |
|---|---|---|
| ProductOrderRank | row_number within order-line concatenation, CreatedDate ASC | Expanded-row deduplication; not first product of order. |
| OrderRank | row_number partition order ID, CreatedDate ASC | Not latest order per account. |
| TotalPriceAmount | output of rank-gated raw line UnitPrice × OrderedQuantity | Gross line selling amount; not order grand total. |
| ProductAmount / OrderQuantity | rank-gated line measures, with formula-specific zero defaults | A stored zero may result from missing input or nonprimary expansion; validate source coverage. |
| LastPurchasedDate | lag(CreatedDate) per customer ASC | Previous expanded row; may be same-order date. Not latest distinct purchase. |
| CustomerAveragePurchase | datediff(current CreatedDate, lagged date), label Days | Interval, not AOV; duplicates can create zero gaps. |
| CustomerBehaviour | frequency-derived New Customers / Repeat Customers | Do not substitute risk/churn categories. |
| InventoryOrderRank (with inventory) | row_number by inventory-location partition, ChangeDateTime DESC | Latest within that partition; prove partition identity and tied timestamps. |
| DaysOfSupply | rank-gated available quantity / aggregate average ordered quantity | Validate aggregate units/time before calling it days; do not infer a daily demand rate. |

A custom or CSV transform may assign different expressions to the same field names; a prior
test profile repeated header amounts across line rows, so never reuse a profile or its snapshot
results without checking the installed transform and source data. Inspect source loads, joins, rank partitions,
output mappings, NULL/zero handling, and primary/key-qualifier definitions. Row metadata alone
cannot prove measure semantics. Order and line sales read the transform's raw-passthrough header
totals once per order (`OrderRank = 1`) and its `Sal_` line measures once per line
(`ProductOrderRank = 1`), falling back to raw DMOs under the
[source check](sql-patterns.md#sales-source-selection); derived segment/category enrichment
requires a unique membership or explicit allocation model. If semantics remain unknown,
withhold the affected metric.

For customer recency use distinct order history with a confirmed as-of and coverage start.
Precomputed recency changes on transform schedule and is not necessarily current. For inventory
prefer actual timestamps over an unexplained rank; missing location/product linkage remains
unavailable. Transform freshness does not establish real-time source state.
