# Promotion recommendations from verified insights

Read when presenting at-risk accounts, products with no sales in an agreed window,
or stale/dead-stock candidates. Include a concise promotion-recommendations section
alongside a nonempty validated list, even when the merchant requested insights only.
Keep the findings and proposed actions distinct. If no candidates qualify, say so;
do not manufacture an audience or a promotion opportunity.

Keep recommendations compact: use one short bullet or table row per distinct
offer/audience group. Reuse the named candidates in the findings without repeating
the entire list or explaining every account/product. Include the brief evidenced
reason, offer concept and duration; no campaign strategy, unsupported uplift or
additional analysis unless requested.

- At-risk accounts: propose a targeted win-back offer for the verified accounts,
  explaining the inactivity or spending-decline evidence and the agreed definition.
- Products with no sales: propose a product-specific trial or cross-sell offer,
  stating the store and no-sale window. No sales in that window does not prove the
  product has never sold, is available, or is eligible for a promotion.
- Stale inventory: propose a clearance/stock-reduction offer only for resolved
  products with validated positive stock and agreed inactivity evidence. State the
  snapshot age and location scope; unmatched products, missing history or ambiguous
  stock are not proven dead stock. An old snapshot alone calls for checking stock
  freshness, not a claim that the goods themselves are stale.

For each recommendation show the named account/product audience, evidenced reason,
offer concept and proposed duration. Default to 45 days; follow the promotion skill's
[scheduling rules](../../b2b-promotion-management/references/scheduling.md)
when proposing concrete dates. Discount type/value, spend thresholds, margin, budget
and expected uplift are not established by transaction history alone. Mark proposed
terms as unconfirmed, briefly identify essential missing commercial inputs, and do not promise a result.
Avoid assigning different unsupported discounts to every listed row; group related
candidates when appropriate without widening the intended audience.

When the merchant asks to suggest or recommend promotions, the recommendation is not
the end: after presenting the validated findings, load b2b-promotion-management and hand
it the recommendations (as many as asked, else up to three) so it shows them as drafts
in its draft promotions widget. The discount type and value are unconfirmed; the
drafts carry its defaults and the merchant can edit them before creating.

Recommendations do not perform writes, and neither does showing a draft. Do not treat an account list as an
existing BuyerGroup; b2b-promotion-management drafts it as a store coupon code limited to
that many uses and shows that reach in the draft. If the merchant asks to
create an offer, hand the selected recommendations, one or several, to
[b2b-promotion-management](../../b2b-promotion-management/SKILL.md), which drafts them together.
That skill owns supported target/audience resolution, the complete draft, explicit
confirmation, creation and readback. Approval of an insight or one draft field is
not approval to create. A nondelegated analytical skill may hand a requested offer
to b2b-promotion-management as a separate workflow. Analytical workers return only
evidence and recommendations; they do not invoke creation, and the insights
orchestrator does not own the promotion workflow.
