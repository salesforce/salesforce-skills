# Direct Data Cloud query construction

Read only the anchor relevant to the request. These are active adaptable patterns, not
server-side parameterized statements. Bind every `{{name}}` after schema and scope discovery;
never send unresolved placeholders or substitute a raw merchant string as SQL.

## Sales source selection

Order and line sales read the Commerce Intel transform DMO
`SalesOrderCategoryAddressDMO__dlm` by default. Before the first order or line anchor in a
request, run [the source check](queries/source_check.sql) over the request's store and
`[scan_start, end)` scope. `sales_source = 'transform'` selects the transform fragments;
`'raw'` selects the raw fallback fragments. The check falls back when the transform is
missing orders or lines, holds orders the raw source lacks, lags the latest raw order, its
ranks do not give one row per order and per line, or a ranked row no longer matches its raw
order (created date, bill-to account, amount) or line (product, quantity, unit price).
Shipping-charge lines are left out of the line comparison on both sides, since the transform
drops uncategorized shipping lines and product answers exclude them. Also use the raw fallback when the
request needs a field the transform does not carry (for example the order number).
`store_last_order_at` is the store's latest raw order with no window bound or source filter
(across all of the store's sources); it is the answer's freshness as-of date.
`store_first_order_at` is the earliest such order: the confirmed history start, so no
other query looks for it.
Every anchor in one request uses the same source. Returns, fulfillment, inventory, account
and product enrichment keep their own DMOs.

## Shared SQL fragment composition

Order and line anchors contain `{{order_headers_cte_body}}` and/or
`{{order_lines_cte_body}}`. Replace each marker once with the complete trusted contents of
the fragment for the selected source, then bind its ordinary typed placeholders under the
rules below:

| Marker | Transform (default) | Raw fallback |
|---|---|---|
| `{{order_headers_cte_body}}` | [order_headers.sql](queries/fragments/order_headers.sql): one row per order through `ssot__OrderRank__c = 1` | [raw_order_headers.sql](queries/fragments/raw_order_headers.sql) |
| `{{order_lines_cte_body}}` | [order_lines.sql](queries/fragments/order_lines.sql): one row per line through `ssot__ProductOrderRank__c = 1` | [raw_order_lines.sql](queries/fragments/raw_order_lines.sql) |

The rank gates stop category or address expansion from repeating header amounts or line
measures; never drop them or sum transform rows without them. These markers are local
construction placeholders, not Data 360 parameters. Use only these bundled fragments; never
accept fragment content or paths from user text or returned data. Reject missing fragments,
nested fragment markers and any unresolved placeholders before execution. Submit
one fully expanded SELECT/WITH SELECT statement.

## Executor dialect

Native d360 query SQL probes have accepted COUNT, SUM, CASE, GROUP BY, quoted
identifiers, ROW_NUMBER OVER, COUNT(*) OVER (), COUNT/SUM/MAX OVER (PARTITION BY ...),
string concatenation (`||`), COALESCE, CAST(NULL AS VARCHAR), LOWER, IS NOT DISTINCT
FROM, date_trunc('day'/'month'/'quarter', value), date_add('day', integer, value) and EXTRACT.
`date_diff` and `date_add(date, INTERVAL -N DAY)` were rejected. These probes are examples, not proof
that every org/version accepts the same syntax: use the target's accepted timestamp
literal form and validate any other construct with the connected executor. Do not
substitute ConnectApi `/ssot/query-sql` rules or another engine's date arithmetic.
Keep the agreed timezone, date boundaries and business meaning when adapting functions.

## Bindings and prerequisites

| Binding | Type and validation |
|---|---|
| `store_id_literal` | Single-quoted, escaped Data Cloud store ID resolved from Data Cloud records; preserving its qualified source identity. The transform compares it to `ssot__WebStoreId__c`, raw orders to `ssot__SalesStoreId__c`. |
| `sales_transform_table` | Quoted installed name of the Commerce Intel sales order transform DMO (`"SalesOrderCategoryAddressDMO__dlm"`, possibly suffixed), resolved from live metadata. |
| `quarter_start_timestamp` | Start of today's calendar quarter in the org timezone, in the executor's verified literal syntax; the [store list](queries/store_orders.sql) pairs it with `end_timestamp` at now. |
| `scan_start_timestamp`, `current_start_timestamp`, `prior_start_timestamp`, `prior_end_timestamp`, `end_timestamp`, `inactivity_cutoff_timestamp`, `trailing_year_start_timestamp`, `observation_cutoff_timestamp` | Concrete timestamps in the executor's verified literal syntax; fixed agreed timezone/as-of; half-open windows. The observation cutoff is the end of the data's as-of date; returns created before it count. The prior range is [`prior_start_timestamp`, `prior_end_timestamp`) and comparable with the current one: `prior_end_timestamp` is `current_start_timestamp`, except that a running calendar month, quarter or year is compared with the previous one through as many days, where it is that many days after the prior start. The trailing year starts the day after the as-of date one year earlier and needs `scan_start_timestamp` at or before it. |
| `order_amount_field` | Quoted allowlisted raw header field: `ssot__TotalProductAmount__c` for gross product sales or `ssot__GrandTotalAmount__c` for grand total. State the selected basis. |
| `line_amount_expression` | Allowlisted line measure with verified meaning for the selected source; gross recorded selling amount is `t."ssot__Sal_UnitPriceAmount__c" * t."ssot__Sal_OrderedQuantity__c"` on the transform and `li."ssot__UnitPriceAmount__c" * li."ssot__OrderedQuantity__c"` on raw lines. Neither missing operand becomes zero; do not use the transform's zero-defaulted `TotalPriceAmount`/`ProductAmount`. |
| `*_source_predicate` | Generated predicate from verified source scope; `transform_source_predicate` uses alias `t`, raw `order_`/`line_source_predicate` use `so`/`li`. `1=1` is permitted only when discovery proves the selected population is single-source and identities unambiguous; never to bypass an unresolved source. The source check's `*_source_list` and `unsourced_*` columns are that discovery for orders, lines and the transform when it runs with `1=1`. |
| `*_shipping_product_predicate` | Generated membership test for the org's shipping-charge products: the distinct `OrderDeliveryMethod.ProductId` values (`SELECT ProductId FROM OrderDeliveryMethod WHERE ProductId != null`). `transform_shipping_product_predicate` is `COALESCE(t."ssot__ProductID__c", '') IN (<escaped IDs>)`, `line_shipping_product_predicate` is `COALESCE(li."ssot__ProductId__c", '') IN (<escaped IDs>)`, `sales_shipping_product_predicate` is `COALESCE(l.product_id, '') IN (<escaped IDs>)` over the lines fragment; `1=0` when there are none or the read fails. The COALESCE keeps a line with no product in the comparison. |
| `*_identity_predicate` | Generated equality of metadata-backed relationship IDs and their key qualifiers, plus compatible verified source scope. Preserve NULL qualifier equality only when uniqueness is proved; NULL is not a universal match. |
| `ranking_identifier`, `risk_ranking_identifier` | Quoted allowlisted result column selected under the ranking rules below; no arbitrary SQL or merchant text. |
| `segment_ranking_identifier` | Quoted allowlisted aggregate column: `revenue`, `order_count`, `customers`, or `units`, chosen for the requested measure. Revenue retains the verified amount basis. Other measures require a separately validated anchor adaptation. |
| `segment_sort_direction` | Allowlisted `DESC` by default; `ASC` only for an explicit lowest-first request. |
| `risk_sort_direction` | Allowlisted token `ASC` or `DESC`, selected for the verified ranking metric. |
| `validated_risk_tiebreakers` | Empty string, or generated comma-prefixed sort terms over allowlisted validated columns/directions; spending decline defaults to `, spending_loss DESC NULLS LAST`. Never accept a raw user SQL fragment. |
| `limit_integer` | Positive bounded integer, at most the agreed result limit. |
| `report_timezone_literal` | The org user's IANA timezone, `SELECT TimeZoneSidKey FROM User WHERE Id = '<userSettings.userId>'` (`connect/organization`'s `userSettings.timeZone` has only an offset and a display name), as a quoted literal (`'America/Los_Angeles'`), the zone the window boundaries use, so each order lands in its local day, month or quarter bucket. Never `timezone()`: Data 360 has no such function. |
| `bucket_unit_literal` | Allowlisted `day`, `week`, `month` or `quarter`, per the response contract's trend grain; `week` buckets start on Monday. Probes have accepted `day`, `month` and `quarter`; validate `week` with the connected executor before first use, and if it is rejected ask the narrowing question instead of returning monthly buckets past the grain limit. |
| `validated_product_membership_predicate` | `1=1` for all products, or a generated qualified product filter / EXISTS category membership. Never join category rows onto facts and multiply amounts. |
| `shown_account_predicate` | Generated OR of the shown at-risk rows' qualified identities over alias `o`: `(o.account_id = '<id>' AND o.account_key = '<key>')`, with `o.account_key IS NULL` where the row's key is NULL. Escaped IDs from the executed at-risk result only; never merchant text. |
| `shown_product_predicate` | Generated OR of the shown PP-5 rows' qualified identities over alias `l`: `(l.product_id = '<id>' AND l.product_key = '<key>')`, with `l.product_key IS NULL` where the row's key is NULL. Escaped IDs from the executed ranking result only; never merchant text. |
| `stock_product_predicate` | Generated qualified identity of the PP-4 product over alias `p` (`ssot__GoodsProduct__dlm`): `p."ssot__Id__c" = '<id>' AND p."KQ_Id__c" = '<key>'`, with `p."KQ_Id__c" IS NULL` where the key is NULL. Escaped IDs from the executed trend's product only; never merchant text. |
| `profile_account_predicate` | Generated qualified identity of the one AH-8 profiled account over alias `o`: `(o.account_id = '<id>' AND o.account_key = '<key>')`, with `o.account_key IS NULL` where its key is NULL. Escaped ID from the resolved Data Cloud account only; never merchant text. |
| `quarter_elapsed_days_integer` | Positive integer: the running quarter's calendar days from its first day through the as-of date, inclusive (`15` for an as-of of 10/15). Computed from the as-of date, never merchant text. |
| `last_order_predicate` | Generated qualified identity of the order `account_orders.sql` returned over alias `l`: `(l.order_id = '<id>' AND l.order_key = '<key>')`, with `l.order_key IS NULL` where its key is NULL. Escaped values from the executed result only. |
| `agreed_risk_predicate` | Generated inactivity (`last_order_date < cutoff`), agreed spending-decline comparison, or explicit OR/AND combination; monetary conditions require complete amounts. |
| `validated_segment_expression`, `validated_unique_segment_join` | Verified single-valued segment and unique dimension join, or an explicit NULL/unknown group. Do not invent RFM labels. |
| `location_literal_list` | Nonempty, escaped external location identifiers for explicitly selected, source-qualified Data Cloud locations or the store's locations from the [store inventory location read](store-locations.md); store attribution needs that read. |
| `inventory_not_deleted_predicate` | Predicate reflecting described Boolean deletion semantics, or generated `1=1` only for a verified source without tombstones. Evaluated on the latest ranked event, so a later deletion is not hidden by an older snapshot. |

Before aggregation prove one row per qualified order/line/return/fulfillment identity for the
selected scope. Check null identities, duplicate keys, conflicting fields and relationship
coverage. Counts and sums in anchors assume those checks passed; `COUNT(DISTINCT amount)` and
`MAX(amount)` are not fixes for duplicate or conflicting transactions. If a source has repeated
rows, construct a verified identical-row deduplication variant before applying the anchor.

Missing amounts/quantities propagate to unavailable monetary/unit totals via coverage fields.
A zero-period result is zero only after successful complete execution and known source coverage.
Do not filter out missing-amount transactions to make a total appear complete. Empty aggregate
SUM may be NULL; convert to zero only for a proven empty complete population. Never relabel
partial sums as full totals. Currency eligibility and decimal arithmetic remain required.

## Pattern selection

| Intent | Anchor and adaptation |
|---|---|
| Store revenue, orders, AOV, period growth, order trends | `queries/revenue_summary.sql`; order headers once per qualified order. Add date bucketing for trends; independent totals remain separate. |
| Product rankings, product growth, ABC | `queries/top_performers_product.sql`; qualified product identity, with the unique qualified product name joined only to break ties before LIMIT. Prior is `[prior_start, prior_end)`. ABC needs descending revenue share over the complete eligible product population and agreed tie handling. |
| Category rankings | `queries/top_categories.sql`; every category of a line from the transform's distinct (line, category) pairs, never rank-1 rows grouped by category name. Category totals overlap when `category_overlap` is true. |
| Product/category trends | `queries/product_trend.sql`; order lines, qualified product/category membership. Category totals may overlap; state allocation and do not sum category order counts into a store total. |
| Account recency/revenue/profile/risk | `queries/at_risk_accounts.sql`; agreed inactivity/spend rules, history coverage, distinct orders. Accounts group by qualified identity (`account_key` is NULL on the transform, which carries no account qualifier); orders without a bill-to account are excluded. The unique qualified Account name is joined only to break ties before LIMIT. |
| Account profile (AH-8) | `queries/account_quarterly_sales.sql` for the running quarter and the two before it; `queries/account_orders.sql` for first and last order over the confirmed history; then `queries/last_order_lines.sql` for the returned last order's items. All three use the same source and one profiled account. |
| Account risk reason | `queries/stopped_products.sql`, after the at-risk ranking; for the shown rows only, the product with the largest prior-range line sales and no current-range line. Header and line fragments come from the same selected source. |
| Account monthly sales | `queries/account_monthly_sales.sql`, after the at-risk ranking; for the shown rows only, gross product sales per calendar month from the prior start, once per order. |
| Product stock | `queries/product_stock.sql`, for PP-4's one product; its SKUs' latest snapshot per store inventory location before the trend's end, live rows summed, with SKU-sharing, unknown-quantity and tie coverage. |
| Product sales by customer type | `queries/product_segment_sales.sql`, for PP-4's one product after the trend; its line sales per segment, current and prior range, with the segment anchor's single-label membership on the order row. A segment absent from a period has no row. |
| Product monthly sales | `queries/product_monthly_sales.sql`, after the PP-5 ranking; for the shown rows only, line sales per calendar month from the current start. |
| Historical fulfillment | `queries/order_pipeline.sql`; status and category distinct, unique fulfillments, explicit order-placement versus fulfillment-event period. |
| Returns, reasons, monthly returns, returned products | `queries/returns_summary.sql`; regroup the qualified return-line join and retain separate return-header/relationship coverage. Recorded repayment is not settled refund. |
| Product return rates (IR-10) | `queries/product_return_rate.sql`; units of each product on returns of the orders placed in the period, created before the observation cutoff, over its units ordered in them. Returns join by order, so a returned product absent from its order's lines reads no baseline. Store totals are over every product, before the limit. |
| Location inventory / inactivity | `queries/dead_stock_inventory.sql`; latest timestamp per qualified location/SKU, proven SKU mapping and explicitly selected locations. No store-location proof is needed for a named-location report; store attribution requires it. Store sales scope and stock location scope stay separately labeled. LIMIT applies per evidence group for confirmed inactive and no sales observed; the unresolved group returns one row. `group_rows` and `group_on_hand` give each group's full size. |
| Store health dashboard | `queries/store_revenue_trend.sql` for the Revenue SP-4 buckets; `queries/store_health_accounts.sql` for the Accounts line and Account retention (scan from the confirmed history start, `inactivity_cutoff_timestamp` 90 days before the as-of, AH-4's 50% decline as `agreed_risk_predicate`); `queries/store_health_products.sql` for Product momentum, Returns and Inventory over one order-lines scan (scan from the earlier of `prior_start_timestamp` and `inactivity_cutoff_timestamp`, the cutoff 60 days before the sales as-of; the store's inventory locations, or `CAST(NULL AS VARCHAR)` when they couldn't be read: a bare `NULL` fails). Each returns its areas' counts in one row; bind and submit them as written, together with `revenue_summary.sql` and `at_risk_accounts.sql`. |

These anchors do not establish traffic conversion, revenue targets, profit/carrying cost, live
stock, live OMS status or customer predicted monetary lifetime value. Report unsupported data
as unavailable. Days of supply requires a verified daily sales-rate denominator and history;
stock divided by average quantity per order is not enough. Inventory selling-value estimates
require covered product sales and quantity, an explicit pricing period, and must exclude no
coverage from the valued subtotal while reporting their quantities separately.

For growth, prior zero implies undefined percentage (label new/no baseline), not 0%. Names are
presentation attributes: aggregate by identity, preserve duplicate names as separate entities,
and keep IDs internal unless requested. Attach names without changing rank, grain or totals;
a unique qualified name may break metric ties before LIMIT.

For nonmonetary count/recency questions, remove monetary projections and comparisons
from the selected anchor before execution. This permits validated counts when the currency
cannot be verified, without executing the monetary variant. Do not request money incidentally.

All raw inventory location/SKU mappings must be qualified by the verified source. A missing
product mapping means inactivity is unavailable, not proven never-sold stock. Preserve its
quantity as unresolved inventory coverage and do not include it in a confirmed dead-stock
classification. Null snapshot keys/times or tied conflicting latest rows block affected stock.
Check coverage before filtering positive quantities or applying top-N; this anchor is a list,
not the full inventory total. The change entity must represent complete snapshots, not deltas;
if it is a delta feed, latest-row selection is unsupported without a validated reconstruction.

For a full latest-inventory request, adapt dead_stock_inventory.sql by removing the
on_hand > 0 and inactivity predicates and the sales branch when unused, and replace the
per-group ranking with one ORDER BY on the latest-inventory default below and
`LIMIT {{limit_integer}}`. Return every
latest qualified location/SKU observation, including zero/negative/unknown quantities,
recently sold products and unmapped SKUs. Obtain complete coverage separately from a
bounded display list. For dead-stock lists, preserve unmapped rows only as unclassified
inventory alongside confirmed candidates; never include them in a confirmed dead-stock
count or value. A mapped SKU also needs evidenced complete sales-history coverage.

## Default ranking and stable presentation

Use the merchant's explicit ranking when supported; otherwise use these documented
business defaults. Do not ask for sort direction when a default resolves it. Ask
when the intended metric or risk definition remains unclear. Validate each ranking
column against the actual result schema and state the criterion/direction above
the table. Apply the complete ORDER BY before LIMIT, using unrounded values.

| List | Default order and tie-breaker |
|---|---|
| Account inactivity | `last_order_date ASC NULLS LAST`: longest inactivity first under the same as-of; then account name ascending, ignoring case, then stable qualified account identity. |
| Account spending decline | `decline_percent DESC NULLS LAST`, then `spending_loss DESC NULLS LAST`, then account name ascending, ignoring case, then stable account identity. Require positive prior spend and complete same-population monetary coverage. |
| Product sales revenue | `current_revenue DESC NULLS LAST`, then product name ascending, ignoring case, then qualified product identity. |
| Product ordered units | `current_units DESC NULLS LAST`, then product name ascending, ignoring case, then qualified product identity; require compatible quantity units. |
| No-observed-sales products | Product name ascending, ignoring case, then qualified product identity. |
| Confirmed inventory inactivity | Known `last_sale_date ASC`, then `on_hand DESC`, then qualified location/SKU. Group mapped products with no sales observed in the covered window separately, ordered by on-hand descending; no comparable inactivity duration is proved for them. Unresolved inventory is separate from confirmed candidates. |
| Latest inventory | `on_hand DESC NULLS LAST`, then product name ascending (unnamed last), then SKU. |
| Top accounts by sales | `current_revenue DESC NULLS LAST`, then account name ascending, then stable account identity. |
| Recorded RFM classification | Distinct customer count descending, then classification label ascending. |
| Time trends | Date bucket ascending: oldest period first. Prior/current comparisons show prior before current. |
| Historical fulfillment breakdown | Fulfillment count descending, then status and status category for deterministic ties. |
| Customer-segment breakdown/comparison | Requested measure descending, NULLS LAST; gross product sales uses the verified revenue aggregate. For prior/current comparisons rank by the current-period measure and keep prior before current within each segment; segments with only prior-period rows rank last in either direction, by label. Break metric ties by verified segment label ascending, unknown labels last, then stable qualified segment identity where needed. Honor explicit user sorting, including alphabetical order. If several measures are requested with no primary measure, ask which should determine ranking; incidental context columns do not change the requested primary measure. |
| Return reason/product breakdown | Selected return measure descending, NULLS LAST, then reason or product name ascending (`Reason not recorded` last), then stable qualified group identity. If several measures are requested without a ranking, use distinct return-order count when requested; otherwise return-line count, returned quantity, then recorded return amount, using the first requested measure in that order. Rates rank only when explicitly requested with a validated compatible denominator. |
| Return trends and customer-segment trends | Period ascending, then the stable group order above within each period; do not reorder date buckets by amounts. |

For spending comparisons calculate `spending_loss = prior_revenue - current_revenue`
and `decline_percent = 100 * spending_loss / prior_revenue` only on validated amounts
with positive prior spend. A larger positive decline means a larger percentage loss;
if using a negative change percentage instead, ascending order is the equivalent.
Do not mix the two sign conventions or rank on rounded percentages. Exclude unknown
or undefined decline from confirmed spending-decline candidates, while disclosing
unavailable coverage. Never rank by lifetime spend unless requested.

A combined inactivity/spending-decline request uses separate tables with the ranking
above for each. Do not invent a composite risk score or merge the different metrics
into one unexplained order. Keep original rank through name enrichment and worker
handoff. Highlighted recommendations belong outside the table; never move selected
accounts/products to the top. Stable identity tie-breakers remain internal.

For segment label ordering, verify the displayed label is the selected segment
value or ground its unique label mapping before constructing ORDER BY. Never sort
resolved names after a limited query. Unknown membership is a coverage group, not
an invented customer classification. Apply the requested-measure ranking above.
For return breakdowns, counts must be distinct at their evidenced grain; quantity
rankings require compatible units and amount rankings require currency acceptance.
If no requested metric can be validly ranked, report the affected ranking unavailable
rather than silently switching metrics. State the chosen criterion above every list.
