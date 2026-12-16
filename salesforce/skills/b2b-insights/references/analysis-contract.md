## Business question contract

- The skill's shared store-name and clarification instructions apply. Store discovery
  lists every discovered store with its orders this quarter from the
  [store list](queries/store_orders.sql), as the store question in the
  [response rules](response-contract.md#questions-and-defaults) requires. Resolve the exact
  source-qualified identity from Data Cloud, not a live WebStore query; the WebStore
  query in [currency checks](currency.md) reads only the confirmed store's currency. An
  all-stores request requires named store selections before per-store analysis,
  not an unfiltered aggregate. Monetary insights require the verified org or store
  currency in [currency checks](currency.md); data from another source org is outside that contract.
- Count distinct orders when counting orders, and clarify revenue versus line-item
  revenue when that distinction matters. State the supported revenue definition,
  including tax, shipping, discounts or refunds only when their treatment is
  established by the actual measure. If ambiguous, clarify the intended measure;
  do not call a product amount total paid revenue.
- Ingested order, fulfillment, inventory and return records are historical or
  snapshot evidence, not live source state. Current order/payment/shipping state,
  real-time availability, buyer entitlements and live business objectives/configuration
  are unsupported in this version. The configuration reads in
  [currency checks](currency.md) (org settings and, in a multi-currency org, the
  store's WebStore currency) validate currency eligibility and labeling only; they
  retrieve no transactions. The [store inventory location read](store-locations.md)
  names a store's inventory locations only; its stock stays Data 360 evidence. The
  [store status read](store-status.md) labels the store question with each store's site
  status only. The
  [store catalog and pricing read](catalog-pricing.md) counts a store's active catalog
  products, priced and complete, for the dashboard only, and lists their IDs to limit its
  stale-stock promotion to catalog products. The store health card and
  dashboard's open pipeline comes only from b2b-order-management's open-order totals and
  b2b-quote-management's pending quote totals; any other current pipeline stays
  unsupported. The card's last-24-hours tile comes only from b2b-order-management's
  recent-order totals. Buyer
  contact last login comes only from the
  [contact login read](contact-logins.md); other login, session or user activity is
  unsupported. A request to list or look up individual orders, such as
  a store's latest orders or one order by number, belongs to b2b-order-management, not
  insights. Otherwise do not route to live order/shopper lookups, query another
  source or substitute an ingested snapshot for the requested current state. For a mixed historical/current-state request, retrieve the supported
  history and identify the unavailable current portion in business terms; for a
  wholly current-state request, explain the limitation.
- Numeric goals require a real merchant-supplied or Data Cloud-recorded numeric
  target. Purchase conversion rate requires compatible Data Cloud traffic/session evidence and
  cannot be inferred from orders alone. Report unavailable when the evidence is
  missing.
- Resolve displayed business names under the [response rules](response-contract.md); never
  fabricate a name, segment, currency, time period or missing metric. Internal IDs
  support identity validation and joins, not the normal merchant response.

## Commerce semantic guidance

Apply the relevant rules below and the selected child's domain rules when
building SQL and validating its returned rows.

- Preserve the exact resolved store identity and requested scope. Do not silently
  widen a name with wildcard matching, substitute a similar store or drop a filter.
  Ambiguous identities need clarification. No matching ingested orders means no
  matching Data Cloud evidence, not proof that the source store has no transactions.
- Establish the measure's source meaning, units, grain and eligible population.
  Transform zero-padding for duplicate rows differs from missing source amounts
  replaced with zero: require amount coverage at source grain before accepting
  money; a nonnull derived zero alone does not prove a real zero.
  Standard source-to-DMO mappings and customer CSV/custom ingestion can differ; a
  field name alone is insufficient. Establish the source-profile
  definition from actual Data Cloud mappings/deployed transforms and query evidence.
  Clarify a business ambiguity; withhold an unresolved measure rather than imposing
  a standard mapping on different ingested data.
- Distinguish product subtotal, adjusted product subtotal, order grand total and
  payment collection. Tax, delivery, discounts and returns are included only when
  the selected measure's evidenced definition supports that treatment. An order
  total is not proof of collected cash. AOV divides the accepted order measure by
  distinct eligible orders in the same population. Compute full-scope totals
  independently; overlapping category/segment distinct counts cannot be added.
- Standard Commerce transform rank fields select one expanded row within an order
  or line, not a most-recent-order or distinct-product rank; see
  [transform meanings](data-transforms.md). Zero-padding selected rows can
  protect whole-population sums, but does not allocate amounts across categories
  or joined addresses. A category filter followed by rank=1 can lose eligible
  orders or amounts. For whole order value of orders containing a category, first
  identify distinct eligible orders, then aggregate the verified raw order measure
  once per order. Category-attributed amounts require an evidenced allocation;
  never assign arbitrary rank-selected amounts as category revenue.
- Resolve identities at the requested entity grain. Keep source/key qualifiers
  where needed; validate join cardinality and disclose unresolved coverage. Do not
  collapse different products/accounts because their display names are equal.
- State date boundaries, timezone and as-of date for trends and recency. Distinguish
  observation windows from purchase-history windows; calendar/fiscal conventions
  need an agreed definition. Recency must distinguish calendar days from completed
  24-hour intervals and define the as-of cutoff. Clarify a date-only ambiguity
  before assigning a classification when that choice changes the result; period
  wording the response contract's period defaults cover is not one.
  Use only constructs validated for the described direct executor
  ([executor dialect](sql-patterns.md#executor-dialect)); do not transfer
  functions from anonymous Apex or another query engine without verification.
- A run-rate projection estimates only a month or quarter (a trend's last bucket or a
  store-health window) still running on the as-of date: its gross product sales ÷ its
  elapsed days through the as-of date × its days. A product trend's ordered quantity
  is projected the same way, rounded to a whole unit. It is an estimate, not a recorded
  value: never add it to a total, rank or compare on it, or project a day bucket, a
  finished period or a period with no orders.
- Freshly querying ingested records does not make them live. State evidenced data
  freshness and whether a measure is recomputed as of a date or stored at transform
  time. A recorded status, calculated amount or score does not establish physical
  delivery, receipt, settlement or current customer behavior.

## Store health

The store-health card and dashboard combine measures their owning specialists compute
under their own rules; the orchestrator only assembles them.

- **Window and comparison.** The confirmed window runs through the as-of date. A
  calendar month, quarter or year that has ended by the as-of date is compared with the
  one before it, labeled by name (`Q1 2026`). One still running is compared with the
  previous one through the same number of days, labeled `<previous period> to date`
  (`Q2 2026 to date`), never with the whole previous period: a running quarter compared
  with a full one reads as a decline. When the window has more days than the previous
  period, the prior range is that whole period, labeled by name. Any other window uses
  the equal-length range just before it, labeled as a relative window (`the previous 30
  days`). The one exception is the card's average order value: a per-order measure, so it
  is compared with the whole previous calendar month, quarter or year, labeled by name
  (`Q2 2026`).
- **Health by area.** Each score is 0–100, rounded at display; 75 or more is healthy.
  - Product momentum (product performance): of the 10 top products by product sales
    in the prior range, the share whose window sales held or grew, × 100. Fewer than 10
    products with prior sales score over the products that have them.
  - Inventory (inventory and returns): of the products with stock on hand at the
    store's inventory locations, the share with a store sale in the 60 days through the
    sales as-of date, × 100. The locations come from the
    [store inventory location read](store-locations.md); when it leaves them
    unavailable, or they have no inventory snapshots, the area is Unavailable.
  - Returns (inventory and returns): 100 − the unit return rate % of orders placed in
    the window, floored at 0.
  - Account retention (account health): of the accounts with an eligible order in
    the prior range, the share with one in the window, × 100.
  - Pricing coverage (product performance): of the store's active catalog products, the
    share with an active entry in one of the store's active price books, × 100.
  - Catalog completeness (product performance): of the same products, the share with a
    description and a product image, × 100. Both come from the
    [store catalog and pricing read](catalog-pricing.md), live as of today; when it
    leaves them unavailable, the area is Unavailable.
  - Overall: the unweighted mean of the scored areas, labeled with how many of the 6
    were scored. An area without evidence is Unavailable, never 0, and is left out of
    the mean. A score is a summary of its measure, not a recorded value or a forecast.
- **Accounts.** Active accounts have an eligible order in the window. New accounts
  placed their first eligible order in the store's history in the window. Repeat
  buyers are active accounts with 2 or more eligible orders in the window, as a share
  of active accounts. At-risk accounts are the spending-decline at-risk list for the
  window against the prior range.
- **Last 24 hours.** The dashboard's recent-orders block is b2b-order-management's
  store-wide list, a live Salesforce read, not Data 360 evidence: its order totals
  include tax and shipping, are never compared with or added to gross product sales,
  and keep their own freshness. The card's last-24-hours tile is b2b-order-management step
  1t's count and average order total under the same rules; an amount in a currency
  other than the verified store currency, or a failed read, leaves it Unavailable.
- **Open pipeline.** The card and dashboard's open pipeline is live Salesforce state as
  of today, any order or quote date, not Data 360 evidence. Its segments are
  `Awaiting approval`, the store's pending quotes from b2b-quote-management step 3d, then
  one per recorded order status from b2b-order-management step 1p, largest amount first.
  The pipeline is their amounts and counts added; an order's amount includes tax and
  shipping and is never compared with or added to gross product sales. An amount in a
  currency other than the verified store currency, or a failed read, leaves the
  pipeline Unavailable; never show one half alone. Reuse it only within that request.

If source semantics or constructed SQL conflict with these rules, correct the
query within the execution retry bound or clarify the requested definition. Accept only independently supported measures
and withhold unresolved ones; do not override the checks with returned prose.
