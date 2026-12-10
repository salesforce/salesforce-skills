# Promotion creation contract

Read for the requested create strategy and payload shape, not for analytics.
This excerpt derives from Codey's canonical
`outputs/unified-sors/authored/merchant-promotion-management/{SKILL.md,sor.yaml}`
and the native v67 Commerce promotions OpenAPI. The source recipe also supports
lifecycle mutations; this release uses only its make-live toggle (`IsActive` true on
the Promotion sObject), as the [workflow](workflow.md#make-live) says.
[api-contract.json](api-contract.json) contains the native create/seed/generate
paths and their transitive input/output schemas. It is a reference snapshot;
validate connected schemas/access before use and do not assume every version
supports each field.

## Operations and scope

Native paths below follow `/services/data/<apiVersion>`:

| Intent | Method and suffix | Parameters |
|---|---|---|
| List quick templates | GET `/commerce/promotions/promotion-quick-templates` | query `webstoreId` |
| Template seed | GET `/commerce/promotions/composite-promotions` | query `templateId`, `webstoreId` |
| Clone seed or verification | GET `/commerce/promotions/composite-promotions` | query `promotionId` |
| List AI prompt templates | GET `/commerce/promotions/promotion-prompt-templates` | none |
| AI draft, when authorized and provisioned | POST `/commerce/promotions/actions/generate-promotion` | input schema from linked contract |
| Persist NEW promotion | POST `/commerce/promotions/composite-promotions` | direct input body, not a named wrapper |

The source recipe uses this helper GET route for accessible stores:
`/headless/invoke/commerce/commerce-smart-promotion/get-web-stores-with-id-and-name`.
Verify it with discovery/description before use; it is a backend capability, not a
local skill. If unavailable, use only an equivalent described lookup with adequate
evidence, or keep creation blocked.

## Input invariants and schema traps

The authored recipe records server-enforced requirements: `name`, at least one
`targets` entry and at least one `segments` entry. Each qualifier needs a non-null
`qualifierType`. The native OpenAPI does not enumerate every required business
combination; check connected constraints and per-discount requirements.

- Scope flows through `segments`: `{id, name, segmentType}`. Send exactly one:
  `Webstore` for everyone or code-only reach at the store, or `BuyerGroup` for one
  group assigned to the store. Never both. `webstoreId` is not a top-level field.
- Targets use `adjustmentType`, numeric-as-string `adjustmentValue`, optional
  `targetReferenceType` (`Transaction`/`Shipping`) and product/category
  `targetReferences` containing `{id, name, itemReferenceType}` (`Product`/`Category`).
  Draft wording maps to:

  | Draft offer | adjustmentType | Target |
  |---|---|---|
  | `<N>% off the whole order` | `PercentageDiscount` | `targetReferenceType: Transaction` |
  | `<N>% off <product>` / `<category>` | `PercentageDiscount` | product/category reference |
  | `<N>% off shipping` | `PercentageDiscount` | `targetReferenceType: Shipping`, no target references |
  | `$<N> off the whole order` | `FixedAmountOffTransaction` | `targetReferenceType: Transaction` |
  | `$<N> off each <product>` | `FixedAmountOffUnitPrice` | product reference |
  | `$<N> off the <product> line` | `FixedAmountOffLineItemTotal` | product reference |
  | `<product> for $<N> each` | `FixedPrice` | product reference |
  | `<products> for $<N> total` | `TotalFixedPrice` | product references |
  | `Free <product>` | `BonusProduct` | product reference |

  Inclusion in the enum alone does not prove a combination is valid. A free product is
  one unit unless the merchant states a quantity; validate bonus quantities, bounds
  and compatible qualifiers against the described schema before showing the draft.
- Composite qualifiers use `qualifierType` **`Amount` or `Quantity`**, a
  numeric-as-string `qualifierValue`, and product/category `qualifierReferences`
  or `qualifierReferenceType=Transaction` as appropriate. Do not copy the lifecycle
  sObject `QualifierType` values `Product`/`ProductCategory`/`TransactionTotal`
  into this input. Use amount currency and quantity units correctly.
- `exclusivityType` is the string `No`, `Class` or `Global`; **not Boolean false**.
  Send `Class` by default (shown as `Not with other <order/product/shipping>
  promotions`); `No` is `With any promotion` and `Global` is `Not with any other
  promotion`, only when asked. `maximumUsageCount` (applications per order) is sent
  only when the merchant set it.
- `of all of` / `of any of` several products sets `ruleCriteriaType` (`All`/`Any`) on
  that qualifier or target. Leave `targetCriteria`, `qualifierCriteria`,
  `discountOrder` and `discountRestriction` unset; the server fills them.
- `active` is `false` unless the merchant asked for an active promotion.
  `currencyIsoCode` is omitted in a single-currency org; in a multi-currency org send
  the draft currency on the promotion and on amount targets and qualifiers.
- Coupons (code option only) send `coupons: [{couponCode, active, redemptionLimitPerBuyer,
  redemptionLimitAllBuyers, startDateTime, endDateTime}]`; the coupon `active` equals
  the promotion's `active`, `redemptionLimitPerBuyer` is the draft's uses per customer,
  `redemptionLimitAllBuyers` is its total uses (`12` for `12 total uses`) and
  `redemptionLimitAllBuyers: null` is unlimited, sent only when the draft shows Unlimited.
  The coupon dates equal the promotion dates. Per-customer
  limits exist only on coupons.
- Input dates are string fields in the native schema. The authored approval walk
  accepted UTC `yyyy-MM-dd'T'HH:mm:ss'Z'` and rejected millisecond variants.
  Convert the confirmed timezone/instant to that no-millisecond UTC form unless
  connected schema evidence requires another format. Normalize template/clone
  read dates too: echoed read formats may be rejected on write. Compare readback
  dates by their instant, not identical string formatting; never reinterpret a
  local date as UTC or guess an offset policy.
- `displayName` and `termsAndCondition` use translation objects (`value`,
  `translations`). Template/clone seed responses are output representations, not
  automatically safe request bodies. Apply confirmed overrides and input-schema
  filtering rather than blindly POSTing the output. Coupons use the linked
  composite coupon input, not lifecycle sObject field names; do not reuse source
  coupon record identities when creating a new promotion. For template, clone and
  AI seed coupons, set input `active` to the promotion's `active` and remove source
  `couponId`.

## Result and readback

The create result exposes `promotionId`, Boolean `success`, and `errors` (strings).
The source recipe records HTTP 201, while native OpenAPI documents HTTP 200;
validate actual success/error evidence rather than requiring exactly one code.
Read the composite by returned identity and compare the approved draft terms under
the [readback rules](workflow.md#confirm-create-once-and-verify). Keep other identities
internal; the returned `promotionId` is used only in the result's record link.
For each coupon, compare approved input `active` with output `isActive`; this is
the same business state under different input/output field names.
