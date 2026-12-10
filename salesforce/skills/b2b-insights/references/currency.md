## Mandatory currency checks

Apply these to every monetary measure: revenue, AOV, product/account/segment
amounts, return values and inventory valuation, including trends and rankings.

Data 360 orders and order lines record no currency. Amounts are taken as recorded in
the currency the store sells in: the org currency in a single-currency org, the
store's default currency in a multi-currency org. Amounts known to be in another
currency (another org's data, converted amounts, or a history known to have used a
different currency) are unsupported; withhold their money.

1. At the start of each monetary request, use `dispatch_readonly` GET
   `/services/data/<apiVersion>/connect/organization` through the same authenticated
   connection and decode `features.multiCurrency`. It must be a Boolean. Missing/null
   flags, the string `"false"`, access errors and incompatible responses do not pass.
   - `false`: the currency is `features.defaultCurrencyIsoCode`.
   - `true`: after the store is confirmed, `dispatch_readonly` GET
     `/services/data/<apiVersion>/query` with
     `SELECT CurrencyIsoCode, SupportedCurrencies FROM WebStore WHERE Id = '<store ID>'`.
     `<store ID>` is the confirmed store's Data 360 `ssot__SalesStoreId__c`, which is the
     WebStore record Id. The currency is the store's `CurrencyIsoCode`; no returned row
     or an empty `CurrencyIsoCode` leaves the currency unverified. `SupportedCurrencies` is a
     semicolon-separated list; when it names any other code or cannot be read, every
     answer with money adds the store-currency clause to its Note:
     `Amounts use <Store>'s default currency (<ISO>); Data 360 doesn't record each order's currency.`

   The currency must be a recognized, nonempty ISO 4217 code. Never default to USD,
   use `userSettings.userDefaultCurrencyIsoCode`, or use
   `Organization.IsMultiCurrencyOrganization` SOQL as a fallback. Reuse this verified
   context only within that request, its child workflows and polls. Refresh for a new
   request, resumed work in a later request, a changed store or a changed connection;
   do not carry one org's or store's currency into another's result.
2. If the currency cannot be verified, report `Currency unverified — monetary result
   unavailable`. Do not execute a monetary query until the currency is verified.
   Independently requested and validated nonmonetary counts may still be queried.
3. Apply the verified code to amounts as recorded; do not convert amounts or invent a
   transaction-currency field/join. An absent transaction currency column does not
   block the answer, and records are never excluded because currency is absent. A SQL
   literal currency label is not denomination evidence.
4. Check constructed/executed SQL, rows and query information for the actual amount field,
   store, period, eligible population and grain. Count orders distinctly; revenue
   and AOV's denominator must refer to the same eligible orders. Joined line or
   category rows must not duplicate order-level revenue; `SUM(DISTINCT amount)`
   is not a valid deduplication of different orders with equal values. AOV with
   zero eligible orders is unavailable, not zero. Do not compute full-scope
   totals/AOV from top-N, truncated or rounded display rows. If incorrect or
   unverifiable, correct the query within the execution contract's retry bound; withhold unresolved money.
5. If returned currency evidence conflicts with the verified code or identifies
   mixed/converted amounts, withhold the affected monetary totals, valuations,
   rankings and comparisons. Explain the conflict; do not relabel, filter away
   conflicting records or show a monetary subset as a workaround. Conversion and
   normalized-currency monetary measures are unsupported in this release, even
   if rates exist. For a different requested reporting currency, explain that
   conversion is unavailable and offer the verified result.
6. Label every accepted monetary column/value with the verified ISO code in the
   [response formats](response-contract.md#formats): headers such as
   `Gross product sales (USD)` and `Average order value (USD)`, and amounts in
   sentences such as `$39,389.81 (USD)`. In a fixed output template the ISO code in
   money headers and after amounts, plus the store-currency clause when it applies, is
   the only currency statement. Ask Data Cloud query to return computed
   aggregates/ratios, not just rows for the model to sum. Preserve source decimal
   values for aggregation and comparisons. If a derived calculation is needed,
   use an available decimal-safe calculator on unrounded inputs; if it cannot be
   validated, request the computed measure from Data Cloud query or withhold it. Do not
   use approximate mental arithmetic or binary floating-point rounding as proof.
   Use currency/source-appropriate display precision; do not assume every currency
   has two decimal places. Follow an evidenced source rounding policy. Otherwise,
   when display rounding is necessary, use decimal rounding half away from zero and disclose the
   display precision; retain unrounded values for calculations and comparisons.
