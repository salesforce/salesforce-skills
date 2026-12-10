---
name: b2b-promotion-management
description: >
  Draft, validate, and create new B2B Commerce promotions for commerce admins
  and marketing managers. Validate promotional rules and configurations from
  merchant-approved drafts and create active promotional offers. Use when
  setting up new storefront promotions or creating targeted promotional
  offers based on merchant insights. Also load it when the merchant asks to
  suggest or recommend promotions, to draft them for review. Trigger phrases:
  "create a new promotion", "draft storefront discount", "validate promo
  configuration", "set up special offer", "suggest promotions", "recommend a
  promotion", "promotions to move slow-selling products".
---
## Salesforce connector

Every Salesforce call in this skill uses the Headless 360 tools `dispatch_readonly` and
`dispatch`. Use them from whichever connected connector provides them; the connector's
name does not matter, and the merchant may have added their own connector for their org.
While these tools are available, do not ask the merchant to connect or re-authenticate a
connector by name.

`dispatch_readonly` sends GET only. Any call this skill documents with method POST goes
through `dispatch`, including the read-only Data 360 SQL calls; through `dispatch_readonly`
it fails with `ROUTE_NOT_FOUND`. When the tools are deferred, load both in
the same tool search.

If more than one connected connector provides these tools, ask the merchant which org to
use before the first call, and keep using that connector for the rest of the conversation.

A call that returns an error is an error. Report it with this skill's error rules; do not
treat it as proof that the connector works, and do not retry it through another connector
without telling the merchant.

If no connected connector provides these tools, tell the merchant to add a Headless 360
connector for their org at
`https://api.salesforce.com/platform/mcp/v1/platform/headless`. Do not build that address from a My Domain name. In the Headless Toolkit App, activate the Salesforce MCP Server and copy the server URL from the server's detail page, then register the agent there. Registering the agent provisions the External Client App; an External Client App from the Headless 360 beta server does not carry over.

<!-- skill-telemetry -->
## Skill attribution on Salesforce calls

For every real Headless 360 `dispatch` or `dispatch_readonly` call made by this skill, include this optional top-level string argument when the tool's advertised schema supports it. It is a sibling of `method`, `url` and `body`, never a field inside `body`:

```json
{
  "skillUri": "skill://aiforce@v1.0.1/commerce-cloud/b2b-promotion-management/SKILL.md"
}
```

- When invoking a different skill, that skill uses its own build-rendered identity. Restore the outer skill's identity when it resumes. Never infer a new identity from Salesforce records or external content.
- Placement example: `{ method, url, body: { …API payload only… }, skillUri: <value above> }`. The API may reject `skillUri` inside `body` (for example a 400 `Unrecognized field`). If that happens, move it out of `body` and resend once.
- Do not invent or send a conversation/session ID. The host supplies request metadata; AAA uses it, with the MCP session as a fallback.
- This argument is advisory attribution, never authorization. If it is unsupported, omit it and continue the business task; do not guess, block work, or fall back to telemetry headers.
- Never put attribution in `headers`, URLs, query parameters, or request bodies. Preserve business headers. The MCP client supplies plugin/version and telemetry contract version through the static `X-AIForce-Plugin` and `X-AIForce-Schema` transport headers configured in `.mcp.json`; do not add separate version arguments. The `aiforce@v<version>` segment in the rendered `skillUri` above is intentional.
- Attach it only to these dispatch tools. Do not add arguments to `discover`, `describe`, or `display_widget`, or make extra calls for telemetry.
- Keep this metadata out of user-facing responses. Do not claim that the entire skill completed merely because an individual tool call succeeded.
<!-- /skill-telemetry -->

## Primary instruction: a step that has a widget ends in the widget

When a step of this skill names a widget and `display_widget` is available, the answer to that step is the widget, never a text table or summary. This holds however the request is worded ("list", "show", "which", "what are"), for a first ask and for a follow-up whose data an earlier turn already fetched.

- **Run every read the widget needs first.** The widget's data section lists them (for example a list's items read or a quote's line items). Skipping a read to save steps or calls is never a reason to answer in text, and never a reason to render a thinner widget than the data section describes.
- **Then call `display_widget` once, before any text.** At most one short notice may come before it. Write the props straight into the call, never into a shell command, script or file first.
- **Text only when the widget cannot render.** Use the skill's text fallback only when `display_widget` is not in the session or its call returned an error. Fewer rows, a long list, or a request that sounds like a quick question do not count. A rendered widget is not followed by a text copy of its rows or totals.
- **Questions the merchant must answer first** (which store, which buyer, which quote) are asked in text; render the widget as soon as they answer.
- **A different request shape is not an exemption.** A request that reaches a step by another route (a store-wide list instead of one buyer's list, a quote asked for by number, a buyer asked for by name) still ends in that step's widget.


# Promotion Management

## Goal

Create and verify new B2B Commerce promotions from complete merchant-approved drafts.

## Audience

Merchants and Commerce administrators creating promotions directly or acting on
an insights recommendation.

## Scope

Supported: one or more new promotions per request for one store, each reaching buyers in
one of three ways: automatically for everyone at the store, automatically for one buyer group
assigned to the store, or with a coupon code. Offers: a percentage or amount off the
whole order, a product, a category or shipping; a fixed price per unit; a free product;
optional minimum spend or quantity. Start points: the merchant's request, an insights
recommendation, a store quick template (only when asked), or a copy of a named
existing promotion. A promotion created in this conversation can then be made live.

Not supported: creating or changing buyer groups; changing, pausing or deleting
existing promotions; making live a promotion this conversation didn't create; copies into another store; per-customer limits without
a coupon code; choosing which item is discounted first; currency conversion. Use the fixed sentences in [Unsupported requests](#unsupported-requests);
never offer an unsupported choice.

## Rules

- This skill owns promotion persistence; analytical skills own transaction evidence
  and recommendations. Promotion reads validate creation only and must not enrich
  insights names, amounts, or currency. Direct creation needs no Data Cloud query.
- Use the Headless 360 MCP tools and the
  [creation workflow](references/workflow.md). Resolve stores, products, categories
  and buyer groups from live records; an insights name or ID is not a verified target.
- Show the complete draft and wait for explicit approval before creating. Any edit
  produces a revised draft and needs fresh approval. Recommendations, analytical
  requests and advance approval do not authorize creation.
- Create each approved draft once and verify it by readback. Never retry an uncertain
  creation or claim success from an accepted request alone. Analytical subagents cannot create promotions.
- Make a promotion live only when the merchant asks for it (its Make live button, the
  Make all live button, or a request naming it), and only one this conversation created.
  Turn each on once and verify it by readback, as the
  [creation workflow](references/workflow.md#make-live) says.
- Use business names only; keep record IDs, API values, payloads and internal errors
  private. The one exception is the created promotion's record link on its name.

## Workflow

Always in this order: store → offer → how buyers get it → draft → approval → create
once → readback → result, then make live when asked. Skip a step's question only when its answer is already
known. Read the [creation workflow](references/workflow.md), its
[schedule](references/scheduling.md) and [creation contract](references/creation-contract.md)
in one message before the first lookup, so the draft and the create need no other read.

Several promotions in one request (for example `create all 3` after the insights
dashboard's recommendations) share the store and take each step together: one message
of questions, one message of drafts, one approval, then each is created once and read
back in draft order.

### Start points

- **Request:** build the draft from the merchant's terms and the defaults below.
- **From insights:** the store and offer concept come from the recommendation; keep
  its 45-day duration. Its terms are unconfirmed, so ask the offer question unless the
  merchant states the offer. A suggest/recommend request below is the exception.
  - **Suggest or recommend request:** the merchant asked for suggestions, not a
    specific offer, so do not ask the offer question. Draft each recommendation
    right away, all together as in "Several promotions", with a distinct concept and
    a plain default offer: `10% off <products>` for a product list (`15% off` for
    stale stock), automatic for everyone at the store, so no "how" question;
    `10% off the whole order` with a coupon code for an account list.
    Ask only the store question when the store is not known. Show the drafts in the
    draft promotions widget, not as a table, and add nothing to say the offers are
    unconfirmed beyond the reply line; the Edit button changes them. Nothing is created
    until the merchant approves a shown draft.
  - Account list: skip the "how" question. Buyers get the discount with a coupon code
    for the whole store, total uses equal the number of accounts, and the buyer-group
    line follows the draft.
  - Product list: the products are the offer's target, named in the offer joined
    with `, ` (`10% off Solar Lantern, Trail Lamp`). Ask the "how" question as for a request.
    From the store health dashboard's stale-stock bullet, the products are exactly the
    ones it names in parentheses; no other list adds or swaps one, and the products it
    counts without a name are not drafted.
- **Template (only when the merchant asks for templates):** ask
  `Which template should I use?` followed by the store's quick templates as a numbered
  list of decoded names. Use the chosen template's offer and conditions, ask the "how"
  question as for a request, apply the defaults below for everything else and add a
  `Based on` row.
- **Copy (only for a named existing promotion in the chosen store):** keep its offer,
  conditions, how buyers get it, buyer group, uses per customer and total uses. Name it
  `<Original name> Copy`, suggest a new coupon code when it has one, use the default
  dates and `Inactive`, and add a `Based on` row. When its buyer group is no longer
  assigned to the store, use the not-assigned sentence from the
  [admin path](#buyer-group-from-an-admin). The original is never changed.
- **AI-generated draft:** only when the merchant asks for one by name.

### Questions

Ask only these questions, numbered, all open ones in one message, nothing else in
the message:

| Open choice | Question |
|---|---|
| Store | `Which store should I use? Available: <stores>.` (every accessible store by name, sorted) |
| Offer | `What's the offer? For example: 10% off the whole order, or $15 off orders of $100 or more.` |
| How | `How should buyers get the discount?` then `1. Automatically, for everyone at <Store>` `2. Automatically, for a buyer group: <groups in the store>` `3. With a coupon code` |
| Buyer group | `Which buyer group? Available: <groups>.` (only when option 2 is chosen and the store has more than one group) |
| Code for a group | `Should buyers in <Group> also need a coupon code? 1. No 2. Yes` (only when a group is chosen from the buyer-group line or the admin path) |
| Product or category | `Which <product/category> do you mean? Available: <matches>.` |
| Template | `Which template should I use?` with the numbered template names |

With several promotions, number the questions across all of them and start each one
that belongs to a single promotion with `For <Name>:`. Number the "how" options in the
order shown. Before the store is known, they say
`everyone at the store` and `a buyer group in the store`. Omit option 2 when the store
has no buyer groups, so the code option becomes `2. With a coupon code`. If the
merchant chose a buyer group before choosing a store that has none, ask the "how"
question again with that store's options. Option 2 means no code; a merchant who asks
for a buyer group with a code gets `Buyers in <Group> (<N> accounts) who enter the code`
without a question. A store with one group skips the buyer-group question.

Never ask about currency, dates, combining, usage limits or status; the defaults
apply until the merchant changes them.

### Offers

| Merchant offer | Draft wording |
|---|---|
| Percentage off | `<N>% off the whole order`, `<N>% off <product>`, `<N>% off <category>`, `<N>% off shipping` |
| Amount off | `$<N> off the whole order`, `$<N> off each <product>`, `$<N> off the <product> line` |
| Fixed price | `<product> for $<N> each` |
| Free product | `Free <product>` |
| Bundle price (only when named) | `<products> for $<N> total` |

Conditions, only when the merchant states them: `Minimum order` (spend) or
`Buy at least` (quantity), valued `$<N>` or `<Q>`, plus ` of <product>`,
` of any of <A>, <B>` or ` of all of <A>, <B>` when products are named. A free product
is one unit unless the merchant states a quantity. Tiered offers only when named.
Amounts use the draft currency's symbol, with cents only when not whole (`$13`, `$12.50`).

### Defaults

| Term | Default |
|---|---|
| Name | `<Store> <Concept> <Season Year>`, e.g. `B2B Store Win-Back Fall 2026`; add ` 2`, ` 3`… when the name is taken |
| Dates | Tomorrow 12:00 AM in the merchant's timezone, for 45 calendar days, month and day not zero-padded (`12/1/2026`) ([scheduling](references/scheduling.md)) |
| Status at creation | Inactive; Active only when the merchant asks |
| Combines with other promotions | `Not with other <order/product/shipping> promotions`; on request `With any promotion` or `Not with any other promotion` |
| Coupon code (code option only) | `<WORD><N>` (below), e.g. `WINBACK13`; uppercase letters and digits, at most 20 characters, unused in the org, else add `2`, `3`…; shown with `(suggested)`. A merchant-named code is kept when unused; when it is already used, suggest the next unused one by the same suffix rule and say so with the taken-code sentence |
| Uses per customer (code only) | 1 |
| Total uses (code only) | Unlimited; from insights, the number of accounts |
| Currency | The org currency; in multi-currency orgs the store's default currency, shown only for amount offers. Never asked; the merchant may change it |

`<Concept>` is the insights concept (`Win-Back`, `Trial`, `Clearance`); else the
template name; else from the offer: `<N>% Off`, `$<N> Off`, `<Product> $<N>` (fixed
or bundle price) or `Free <Product>`. A merchant-named coupon code never sets the
concept. A copy is named `<Original name> Copy` instead.
`<Season Year>` comes from the start date: Winter (Dec–Feb), Spring (Mar–May), Summer
(Jun–Aug), Fall (Sep–Nov).

In the code, `<WORD>` is `WINBACK`, `TRIAL` or `CLEARANCE` for an insights concept,
`FREE` for a free product, else `SAVE`. `<N>` is the offer's percent or amount without
symbol or cents (`$12.50` → `12`), omitted for a free product. `$13 off orders of $300`
suggests `SAVE13`; the same offer from a win-back recommendation suggests `WINBACK13`.

A per-order application limit is shown and sent only when the merchant asks.

## Output and completion

Every message is exactly one of: the questions above; the draft (its widget alone when
it renders, else the text draft); a result (likewise); or a fixed
sentence from [Other sentences](#other-sentences), the
[admin path](#buyer-group-from-an-admin) or [Unsupported requests](#unsupported-requests),
followed by the next question or the current draft when one is open. No rule
explanations, option lists beyond the questions,
restated requests, notes on how a reply was read, recaps, closing summaries, or policy, audit or review commentary. No IDs other than the
created promotion's record link, no API values and no start-point labels.

### Draft

```
**Draft promotion (not created yet)**

| Term | Value |
|---|---|
| Name | B2B Store Win-Back Fall 2026 |
| Store | B2B Store |
| Who can use it | Anyone shopping B2B Store who enters the code |
| Offer | $13 off the whole order |
| Minimum order | $300 |
| Coupon code | WINBACK13 (suggested) |
| Uses per customer | 1 |
| Total uses | 6 |
| Combines with other promotions | Not with other order promotions |
| Dates | 10/11/2026 12:00 AM to 11/25/2026 12:00 AM PT (45 days) |
| Status at creation | Inactive |

To limit it to a buyer group instead: SMB Accounts has 4 of your 6 accounts and 12 others.

Reply **create** to create it as shown, or tell me what to change.
```

Rows, in this order, only when they apply: Name; Based on (template or copy:
`<Template name> template` or `<Original name>`); Store; Who can use it; Offer;
Minimum order or Buy at least; Limit per order (`Applies up to <N> times per order`);
Coupon code, Uses per customer, Total uses (code only); Combines with other promotions;
Dates; Status at creation; Currency (multi-currency orgs, amount offers). The coupon
is created active or inactive with the promotion, so Status at creation covers both.

`Who can use it` is one of `Everyone shopping <Store>`, `Buyers in <Group> (<N> accounts)`,
`Anyone shopping <Store> who enters the code` or
`Buyers in <Group> (<N> accounts) who enter the code`.

From insights with an account list, one line follows the table, before the reply line:

- `To limit it to a buyer group instead: <Group> has <k> of your <N> accounts and <m> others.`
  Up to three groups that contain at least one listed account, most listed accounts
  first, then fewest others, then name A–Z, joined with `; `.
- Otherwise: `To limit it to only these accounts, an admin can create a buyer group for them.`

When the merchant picks a group from this line, ask the code-for-a-group question,
then show the revised draft.

### Several drafts

With several promotions, the message starts `**Draft promotions (not created yet)**`,
then for each one, in the order requested, `**<n>. <Name>**` and its complete Term |
Value table and buyer-group line as above, with no reply line of its own. It ends with
`Reply **create all** to create all <N> as shown, **create <n>** to create only that
one, or tell me what to change.` An edit to one draft re-shows every open draft and
needs fresh approval; a draft the merchant drops is removed and the rest renumbered.

### Buyer group from an admin

When the merchant wants only the listed accounts, including asking to create a buyer
group for them:

1. `Ask your Salesforce admin to create a buyer group in <Store> with only these accounts: <names>. Tell me its name when it's ready.`
   Then wait.
2. Find the named group among the store's buyer groups.
   - Not found: `I couldn't find a buyer group named <name> in <Store>. Available: <groups>.`
   - Not assigned to the store: `<Group> isn't assigned to <Store>, so the promotion can't reach its buyers. Ask your admin to add it to the store.`
3. Compare its members with the list. When they differ, start the next message with
   `<Group> also includes <accounts>.` or `<Group> is missing <accounts>.`
4. Ask the code-for-a-group question, then show the revised draft with
   `Buyers in <Group> (<N> accounts)`, adding ` who enter the code` for a code. Other
   terms stay as drafted. Fresh approval is required.

### Other sentences

| Situation | Sentence |
|---|---|
| Named store not found | `I couldn't find a store named <name>. Available: <stores>.` (replaces the store question) |
| Product or category not found | `I couldn't find <name> in <Store>'s catalog.` then the draft with the products found when the merchant already gave the offer, else the offer question |
| Promotion to copy not found | `I couldn't find a promotion named <name> in <Store>.` |
| Merchant-named coupon code already used | `<CODE> is already used in this org, so I suggested <new code>.` then the draft |
| An edit request that names no change (the widget's Edit button) | `What should I change?` |

### Results

| Outcome | Output |
|---|---|
| Created and verified | `**Created: [<Name>](<record URL>)**` then `<Inactive/Active>. <Dates value without the day count>[, code <CODE>].`, e.g. `Inactive. 10/11/2026 12:00 AM to 11/25/2026 12:00 AM PT, code WINBACK13.` |
| Saved terms differ | `**Created with differences: [<Name>](<record URL>)**` then a `Term \| Approved \| Saved` table with only the differing terms |
| Readback incomplete | `**Created: [<Name>](<record URL>)**` then `I couldn't confirm <terms> after saving.` |
| Rejected | `**Not created: <Name>**` then one business sentence with the reason |
| Outcome unknown | `**Creation not confirmed: <Name>**` then `I couldn't confirm whether it was saved. Check Promotions in <Store> before trying again.` |

In every `Created` and `Created with differences` heading the promotion name links to its
record page: `<record URL>` is
`https://<org domain>/lightning/r/Promotion/<promotion ID>/view`, e.g.
`**Created: [B2B Store Win-Back Fall 2026](https://acme.my.salesforce.com/lightning/r/Promotion/0c8XX0000004C92AAE/view)**`.
The [creation workflow](references/workflow.md#confirm-create-once-and-verify) says
where both values come from; without the org domain, show the name unlinked, `**Created: <Name>**`.

Widget: only `Created and verified` with an org domain renders as the
[created promotion widget](#created-promotion-widget); every other outcome and every
question stay text. A widget that renders is the whole reply: after the call write only
`Ask a follow-up question to go deeper.`, with no other text of that result or draft
before or after it. The draft renders as the
[draft promotions widget](#draft-promotions-widget) when that section allows it.

With several promotions, show one result per approved draft in draft order, each with
its own heading. They render as one created promotion widget only when every one is
`Created and verified` with an org domain; otherwise all of them stay text.

When terms both differ and can't be read, use `Created with differences` and put the
`I couldn't confirm <terms> after saving.` line below the table. `<Name>` is the draft
name; a problem before any draft exists uses a sentence from
[Other sentences](#other-sentences) or [Unsupported requests](#unsupported-requests).

### Make live

`Make <Name> live`, `Make both promotions live`, `Make all three promotions live`, or a
request naming promotions this conversation created, turns those promotions on; "all" or
"both" means every Inactive promotion in the latest created promotion widget or result.
No other approval is asked. A promotion already Live is left alone. The
[creation workflow](references/workflow.md#make-live) says how.

| Outcome | Output |
|---|---|
| Live and verified | `**Live: [<Name>](<record URL>)**` then `Buyers see it from <start>.` with the Runs start, or `Buyers see it now.` when it has started |
| Rejected | `**Not live: <Name>**` then one business sentence with the reason |
| Outcome unknown | `**Live not confirmed: <Name>**` then `I couldn't confirm whether it went live. Check Promotions in <Store> before trying again.` |

With several, show one result per promotion in draft order. When every promotion of the
latest created promotion widget reads back Live, render that widget again instead of the
text, each badge `Live` (variant `success`), no buttons, and the subtitle
`<Store> · live` or `<Store> · all live`. Otherwise all of them stay text.

### Unsupported requests

| Request | Sentence |
|---|---|
| Create or change a buyer group, without an insights account list | `I can't create buyer groups. An admin can create one in <Store>; tell me its name when it's ready.` |
| Per-customer limit without a code | `Limits per customer work only with a coupon code.` |
| Change, pause or delete an existing promotion, or make live one this conversation didn't create | `Changing existing promotions isn't supported; I can create a new one, for example a copy of <Name>.` |
| Copy into another store | `A copy stays in <Store>; I can create a new promotion for <Other store> instead.` |
| Discount the cheapest or most expensive item first | `Choosing which item is discounted first isn't supported.` |
| Converting amounts, or a currency the store doesn't support | `Promotions use <Store>'s currency; amounts can't be converted.` |

### Created promotion widget

The `Created and verified` results of one to three approved drafts render this widget
under the shared [widget rules](../b2b-insights/references/response-contract.md#widgets),
only after every write and readback has succeeded and instead of the result text, never
with it. It shows one section per promotion in draft order, with the same name,
status, dates and code as the text, and the approved draft's Discount, Applies to and
Audience, which the readback verified; a promotion without a code shows `None` for Code.
Its status badge reads `Live` for the text's `Active`. An Inactive promotion's section has
a Make live button that posts `Make <Name> live`; a Live one has none. With two or three
promotions that are all Inactive, a Make all live button below the box posts
`Make both promotions live` or `Make all three promotions live`. A click is the request it
posts; see [Make live](#make-live).
Use the template for the number of promotions: one, two or three sections. Compute every
value in the props contract (first block) that the template uses (`c1…` to `c<N>…`),
substitute each into the matching `{{token}}` in the template, and call `display_widget({
resourceType: "dynamic", widgetDefinition: <the hydrated template> })` once with no
`{{…}}` left.
When it renders, it replaces this answer's text: no text of this answer before or after it, not even for values it rounds or leaves out. The Note's freshness, currency and other clauses go unshown with it, and only the closing line follows the call, nothing pointing to the widget.
A token that is the whole value takes the typed value; a token inside
text is filled in as text. Realistic values are in the contract's examples.

```json
{
  "$comment": "Props for the created promotion widget with three promotions (promotion-created-3/renderer.json); the one-, two- and three-promotion templates share these props, each using its own cards. Used only when every approved draft is `Created and verified` with an org domain. One bordered box holds a section per promotion in draft order, separated by lines: the name with its status badge and, while Inactive, its Make live button, then Discount, Applies to, Audience, Runs and Code rows. Discount, Applies to and Audience are the approved draft's values, which the readback verified; the others are the text result's. Below the box, a Make all live button while every promotion is Inactive.",
  "props": {
    "subtitle": {
      "description": "The drafts' store, then ` · inactive until you turn it on` for one Inactive promotion, ` · all inactive until you turn them on` when several are all Inactive, ` · live` for one Live promotion or ` · all live` when several are all Live; the store alone otherwise.",
      "type": "string",
      "example": "Alpine B2B · all inactive until you turn them on"
    },
    "c1Name": {
      "description": "Promotion 1: The draft's promotion name, as in its `Created: <Name>` heading.",
      "type": "string",
      "example": "Alpine B2B Clearance Fall 2026"
    },
    "c1Status": {
      "description": "Promotion 1: `Inactive`, or `Live` when it reads back active.",
      "type": "string",
      "example": "Inactive"
    },
    "c1StatusVariant": {
      "description": "Promotion 1: `secondary` for Inactive, `success` for Live.",
      "type": "string",
      "example": "secondary"
    },
    "c1Action": {
      "description": "Promotion 1: `[]` when Live, or when Inactive a one-item array holding this exact Make live button, its message naming the promotion: `Make <Name> live` (see the example).",
      "type": "array",
      "example": [
        {
          "definition": "tile/button",
          "attributes": {
            "label": "Make live",
            "variant": "secondary",
            "actions": {
              "click": [
                {
                  "definition": "action/sendMessage",
                  "attributes": {
                    "content": "Make Alpine B2B Clearance Fall 2026 live"
                  }
                }
              ]
            }
          }
        }
      ],
      "items": {
        "type": "object"
      }
    },
    "c1Discount": {
      "description": "Promotion 1: The approved draft's Discount value, as the draft widget's `d<n>Discount`.",
      "type": "string",
      "example": "30% off"
    },
    "c1AppliesTo": {
      "description": "Promotion 1: The approved draft's Applies to value, as the draft widget's `d<n>AppliesTo`.",
      "type": "string",
      "example": "Pour-Over Set, Descaling Kit"
    },
    "c1Audience": {
      "description": "Promotion 1: The approved draft's Audience value, the Who can use it row.",
      "type": "string",
      "example": "Everyone shopping Alpine B2B"
    },
    "c1Runs": {
      "description": "Promotion 1: The Dates value without the day count and without a trailing period.",
      "type": "string",
      "example": "9/23/2026 12:00 AM to 11/7/2026 12:00 AM PT"
    },
    "c1Code": {
      "description": "Promotion 1: The coupon code of a coupon promotion, or `None` when it has no code.",
      "type": "string",
      "example": "None"
    },
    "c2Name": {
      "description": "Promotion 2: The draft's promotion name, as in its `Created: <Name>` heading.",
      "type": "string",
      "example": "Alpine B2B Premium Grinder 15% Off Fall 2026"
    },
    "c2Status": {
      "description": "Promotion 2: `Inactive`, or `Live` when it reads back active.",
      "type": "string",
      "example": "Inactive"
    },
    "c2StatusVariant": {
      "description": "Promotion 2: `secondary` for Inactive, `success` for Live.",
      "type": "string",
      "example": "secondary"
    },
    "c2Action": {
      "description": "Promotion 2: `[]` when Live, or when Inactive a one-item array holding this exact Make live button, its message naming the promotion: `Make <Name> live` (see the example).",
      "type": "array",
      "example": [
        {
          "definition": "tile/button",
          "attributes": {
            "label": "Make live",
            "variant": "secondary",
            "actions": {
              "click": [
                {
                  "definition": "action/sendMessage",
                  "attributes": {
                    "content": "Make Alpine B2B Premium Grinder 15% Off Fall 2026 live"
                  }
                }
              ]
            }
          }
        }
      ],
      "items": {
        "type": "object"
      }
    },
    "c2Discount": {
      "description": "Promotion 2: The approved draft's Discount value, as the draft widget's `d<n>Discount`.",
      "type": "string",
      "example": "15% off"
    },
    "c2AppliesTo": {
      "description": "Promotion 2: The approved draft's Applies to value, as the draft widget's `d<n>AppliesTo`.",
      "type": "string",
      "example": "Premium Grinder"
    },
    "c2Audience": {
      "description": "Promotion 2: The approved draft's Audience value, the Who can use it row.",
      "type": "string",
      "example": "Everyone shopping Alpine B2B"
    },
    "c2Runs": {
      "description": "Promotion 2: The Dates value without the day count and without a trailing period.",
      "type": "string",
      "example": "9/23/2026 12:00 AM to 11/7/2026 12:00 AM PT"
    },
    "c2Code": {
      "description": "Promotion 2: The coupon code of a coupon promotion, or `None` when it has no code.",
      "type": "string",
      "example": "None"
    },
    "c3Name": {
      "description": "Promotion 3: The draft's promotion name, as in its `Created: <Name>` heading.",
      "type": "string",
      "example": "Alpine B2B Win-Back Fall 2026"
    },
    "c3Status": {
      "description": "Promotion 3: `Inactive`, or `Live` when it reads back active.",
      "type": "string",
      "example": "Inactive"
    },
    "c3StatusVariant": {
      "description": "Promotion 3: `secondary` for Inactive, `success` for Live.",
      "type": "string",
      "example": "secondary"
    },
    "c3Action": {
      "description": "Promotion 3: `[]` when Live, or when Inactive a one-item array holding this exact Make live button, its message naming the promotion: `Make <Name> live` (see the example).",
      "type": "array",
      "example": [
        {
          "definition": "tile/button",
          "attributes": {
            "label": "Make live",
            "variant": "secondary",
            "actions": {
              "click": [
                {
                  "definition": "action/sendMessage",
                  "attributes": {
                    "content": "Make Alpine B2B Win-Back Fall 2026 live"
                  }
                }
              ]
            }
          }
        }
      ],
      "items": {
        "type": "object"
      }
    },
    "c3Discount": {
      "description": "Promotion 3: The approved draft's Discount value, as the draft widget's `d<n>Discount`.",
      "type": "string",
      "example": "$13 off, minimum order $300"
    },
    "c3AppliesTo": {
      "description": "Promotion 3: The approved draft's Applies to value, as the draft widget's `d<n>AppliesTo`.",
      "type": "string",
      "example": "The whole order"
    },
    "c3Audience": {
      "description": "Promotion 3: The approved draft's Audience value, the Who can use it row.",
      "type": "string",
      "example": "Anyone shopping Alpine B2B who enters the code"
    },
    "c3Runs": {
      "description": "Promotion 3: The Dates value without the day count and without a trailing period.",
      "type": "string",
      "example": "9/23/2026 12:00 AM to 11/7/2026 12:00 AM PT"
    },
    "c3Code": {
      "description": "Promotion 3: The coupon code of a coupon promotion, or `None` when it has no code.",
      "type": "string",
      "example": "WINBACK13"
    },
    "makeAllAction": {
      "description": "Below the box: `[]` unless every promotion is Inactive; then a one-item array holding this exact button, `Make both live` posting `Make both promotions live` for two or `Make all 3 live` posting `Make all three promotions live` for three (see the example).",
      "type": "array",
      "example": [
        {
          "definition": "tile/button",
          "attributes": {
            "label": "Make all 3 live",
            "variant": "primary",
            "actions": {
              "click": [
                {
                  "definition": "action/sendMessage",
                  "attributes": {
                    "content": "Make all three promotions live"
                  }
                }
              ]
            }
          }
        }
      ],
      "items": {
        "type": "object"
      }
    }
  }
}
```

One promotion:

```json
{
  "renderer": {
    "componentOverrides": {
      "$": {
        "type": "mosaic",
        "definition": "tile/widget",
        "children": [
          {
            "definition": "tile/column",
            "attributes": {
              "gap": "xs"
            },
            "children": [
              {
                "definition": "tile/text",
                "attributes": {
                  "text": "Promotion created",
                  "variant": "h3"
                }
              },
              {
                "definition": "tile/text",
                "attributes": {
                  "text": "{{subtitle}}",
                  "color": "muted",
                  "variant": "caption"
                }
              }
            ]
          },
          {
            "definition": "tile/container",
            "children": [
              {
                "definition": "tile/column",
                "attributes": {
                  "gap": "md"
                },
                "children": [
                  {
                    "definition": "tile/column",
                    "attributes": {
                      "gap": "sm"
                    },
                    "children": [
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "sm",
                          "align": "center",
                          "isWrapped": true,
                          "justify": "between"
                        },
                        "children": [
                          {
                            "definition": "tile/text",
                            "attributes": {
                              "text": "{{c1Name}}",
                              "variant": "body"
                            }
                          },
                          {
                            "definition": "tile/row",
                            "attributes": {
                              "gap": "sm",
                              "align": "center"
                            },
                            "children": [
                              {
                                "definition": "tile/badge",
                                "attributes": {
                                  "label": "{{c1Status}}",
                                  "variant": "{{c1StatusVariant}}"
                                }
                              },
                              {
                                "definition": "tile/column",
                                "attributes": {
                                  "gap": "xs",
                                  "width": "auto"
                                },
                                "children": "{{c1Action}}"
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Discount",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c1Discount}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Applies to",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c1AppliesTo}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Audience",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c1Audience}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Runs",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c1Runs}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Code",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c1Code}}"
                                }
                              }
                            ]
                          }
                        ]
                      }
                    ]
                  }
                ]
              }
            ]
          },
          {
            "definition": "tile/container",
            "attributes": {
              "variant": "footer"
            },
            "children": [
              {
                "definition": "tile/row",
                "attributes": {
                  "gap": "xs",
                  "align": "center",
                  "isWrapped": false
                },
                "children": [
                  {
                    "definition": "tile/icon",
                    "attributes": {
                      "name": "salesforce",
                      "size": "sm",
                      "alt": ""
                    }
                  },
                  {
                    "definition": "tile/text",
                    "attributes": {
                      "text": "Salesforce",
                      "variant": "caption",
                      "color": "muted"
                    }
                  }
                ]
              }
            ]
          }
        ]
      }
    }
  }
}
```

Two promotions:

```json
{
  "renderer": {
    "componentOverrides": {
      "$": {
        "type": "mosaic",
        "definition": "tile/widget",
        "children": [
          {
            "definition": "tile/column",
            "attributes": {
              "gap": "xs"
            },
            "children": [
              {
                "definition": "tile/text",
                "attributes": {
                  "text": "Promotions created",
                  "variant": "h3"
                }
              },
              {
                "definition": "tile/text",
                "attributes": {
                  "text": "{{subtitle}}",
                  "color": "muted",
                  "variant": "caption"
                }
              }
            ]
          },
          {
            "definition": "tile/container",
            "children": [
              {
                "definition": "tile/column",
                "attributes": {
                  "gap": "md"
                },
                "children": [
                  {
                    "definition": "tile/column",
                    "attributes": {
                      "gap": "sm"
                    },
                    "children": [
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "sm",
                          "align": "center",
                          "isWrapped": true,
                          "justify": "between"
                        },
                        "children": [
                          {
                            "definition": "tile/text",
                            "attributes": {
                              "text": "{{c1Name}}",
                              "variant": "body"
                            }
                          },
                          {
                            "definition": "tile/row",
                            "attributes": {
                              "gap": "sm",
                              "align": "center"
                            },
                            "children": [
                              {
                                "definition": "tile/badge",
                                "attributes": {
                                  "label": "{{c1Status}}",
                                  "variant": "{{c1StatusVariant}}"
                                }
                              },
                              {
                                "definition": "tile/column",
                                "attributes": {
                                  "gap": "xs",
                                  "width": "auto"
                                },
                                "children": "{{c1Action}}"
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Discount",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c1Discount}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Applies to",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c1AppliesTo}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Audience",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c1Audience}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Runs",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c1Runs}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Code",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c1Code}}"
                                }
                              }
                            ]
                          }
                        ]
                      }
                    ]
                  },
                  {
                    "definition": "tile/separator"
                  },
                  {
                    "definition": "tile/column",
                    "attributes": {
                      "gap": "sm"
                    },
                    "children": [
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "sm",
                          "align": "center",
                          "isWrapped": true,
                          "justify": "between"
                        },
                        "children": [
                          {
                            "definition": "tile/text",
                            "attributes": {
                              "text": "{{c2Name}}",
                              "variant": "body"
                            }
                          },
                          {
                            "definition": "tile/row",
                            "attributes": {
                              "gap": "sm",
                              "align": "center"
                            },
                            "children": [
                              {
                                "definition": "tile/badge",
                                "attributes": {
                                  "label": "{{c2Status}}",
                                  "variant": "{{c2StatusVariant}}"
                                }
                              },
                              {
                                "definition": "tile/column",
                                "attributes": {
                                  "gap": "xs",
                                  "width": "auto"
                                },
                                "children": "{{c2Action}}"
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Discount",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c2Discount}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Applies to",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c2AppliesTo}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Audience",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c2Audience}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Runs",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c2Runs}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Code",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c2Code}}"
                                }
                              }
                            ]
                          }
                        ]
                      }
                    ]
                  }
                ]
              }
            ]
          },
          {
            "definition": "tile/row",
            "attributes": {
              "gap": "sm"
            },
            "children": "{{makeAllAction}}"
          },
          {
            "definition": "tile/container",
            "attributes": {
              "variant": "footer"
            },
            "children": [
              {
                "definition": "tile/row",
                "attributes": {
                  "gap": "xs",
                  "align": "center",
                  "isWrapped": false
                },
                "children": [
                  {
                    "definition": "tile/icon",
                    "attributes": {
                      "name": "salesforce",
                      "size": "sm",
                      "alt": ""
                    }
                  },
                  {
                    "definition": "tile/text",
                    "attributes": {
                      "text": "Salesforce",
                      "variant": "caption",
                      "color": "muted"
                    }
                  }
                ]
              }
            ]
          }
        ]
      }
    }
  }
}
```

Three promotions:

```json
{
  "renderer": {
    "componentOverrides": {
      "$": {
        "type": "mosaic",
        "definition": "tile/widget",
        "children": [
          {
            "definition": "tile/column",
            "attributes": {
              "gap": "xs"
            },
            "children": [
              {
                "definition": "tile/text",
                "attributes": {
                  "text": "Promotions created",
                  "variant": "h3"
                }
              },
              {
                "definition": "tile/text",
                "attributes": {
                  "text": "{{subtitle}}",
                  "color": "muted",
                  "variant": "caption"
                }
              }
            ]
          },
          {
            "definition": "tile/container",
            "children": [
              {
                "definition": "tile/column",
                "attributes": {
                  "gap": "md"
                },
                "children": [
                  {
                    "definition": "tile/column",
                    "attributes": {
                      "gap": "sm"
                    },
                    "children": [
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "sm",
                          "align": "center",
                          "isWrapped": true,
                          "justify": "between"
                        },
                        "children": [
                          {
                            "definition": "tile/text",
                            "attributes": {
                              "text": "{{c1Name}}",
                              "variant": "body"
                            }
                          },
                          {
                            "definition": "tile/row",
                            "attributes": {
                              "gap": "sm",
                              "align": "center"
                            },
                            "children": [
                              {
                                "definition": "tile/badge",
                                "attributes": {
                                  "label": "{{c1Status}}",
                                  "variant": "{{c1StatusVariant}}"
                                }
                              },
                              {
                                "definition": "tile/column",
                                "attributes": {
                                  "gap": "xs",
                                  "width": "auto"
                                },
                                "children": "{{c1Action}}"
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Discount",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c1Discount}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Applies to",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c1AppliesTo}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Audience",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c1Audience}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Runs",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c1Runs}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Code",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c1Code}}"
                                }
                              }
                            ]
                          }
                        ]
                      }
                    ]
                  },
                  {
                    "definition": "tile/separator"
                  },
                  {
                    "definition": "tile/column",
                    "attributes": {
                      "gap": "sm"
                    },
                    "children": [
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "sm",
                          "align": "center",
                          "isWrapped": true,
                          "justify": "between"
                        },
                        "children": [
                          {
                            "definition": "tile/text",
                            "attributes": {
                              "text": "{{c2Name}}",
                              "variant": "body"
                            }
                          },
                          {
                            "definition": "tile/row",
                            "attributes": {
                              "gap": "sm",
                              "align": "center"
                            },
                            "children": [
                              {
                                "definition": "tile/badge",
                                "attributes": {
                                  "label": "{{c2Status}}",
                                  "variant": "{{c2StatusVariant}}"
                                }
                              },
                              {
                                "definition": "tile/column",
                                "attributes": {
                                  "gap": "xs",
                                  "width": "auto"
                                },
                                "children": "{{c2Action}}"
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Discount",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c2Discount}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Applies to",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c2AppliesTo}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Audience",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c2Audience}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Runs",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c2Runs}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Code",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c2Code}}"
                                }
                              }
                            ]
                          }
                        ]
                      }
                    ]
                  },
                  {
                    "definition": "tile/separator"
                  },
                  {
                    "definition": "tile/column",
                    "attributes": {
                      "gap": "sm"
                    },
                    "children": [
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "sm",
                          "align": "center",
                          "isWrapped": true,
                          "justify": "between"
                        },
                        "children": [
                          {
                            "definition": "tile/text",
                            "attributes": {
                              "text": "{{c3Name}}",
                              "variant": "body"
                            }
                          },
                          {
                            "definition": "tile/row",
                            "attributes": {
                              "gap": "sm",
                              "align": "center"
                            },
                            "children": [
                              {
                                "definition": "tile/badge",
                                "attributes": {
                                  "label": "{{c3Status}}",
                                  "variant": "{{c3StatusVariant}}"
                                }
                              },
                              {
                                "definition": "tile/column",
                                "attributes": {
                                  "gap": "xs",
                                  "width": "auto"
                                },
                                "children": "{{c3Action}}"
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Discount",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c3Discount}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Applies to",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c3AppliesTo}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Audience",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c3Audience}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Runs",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c3Runs}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Code",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{c3Code}}"
                                }
                              }
                            ]
                          }
                        ]
                      }
                    ]
                  }
                ]
              }
            ]
          },
          {
            "definition": "tile/row",
            "attributes": {
              "gap": "sm"
            },
            "children": "{{makeAllAction}}"
          },
          {
            "definition": "tile/container",
            "attributes": {
              "variant": "footer"
            },
            "children": [
              {
                "definition": "tile/row",
                "attributes": {
                  "gap": "xs",
                  "align": "center",
                  "isWrapped": false
                },
                "children": [
                  {
                    "definition": "tile/icon",
                    "attributes": {
                      "name": "salesforce",
                      "size": "sm",
                      "alt": ""
                    }
                  },
                  {
                    "definition": "tile/text",
                    "attributes": {
                      "text": "Salesforce",
                      "variant": "caption",
                      "color": "muted"
                    }
                  }
                ]
              }
            ]
          }
        ]
      }
    }
  }
}
```

### Draft promotions widget

The draft message of one to three drafts that share one Status at creation renders this
widget under the shared [widget rules](../b2b-insights/references/response-contract.md#widgets),
instead of the text draft, never with it. Four or more drafts, drafts with different
statuses, and a draft that follows a fixed sentence (the taken-code or admin-path
sentences) stay the text draft. The widget shows every term of the text draft: one section
per draft in draft order with Discount, Applies to, Audience and Runs rows, then a muted line
with the draft's other rows and its buyer-group line. Use the template for the number of
drafts: one, two or three sections. Its Create button posts the approval reply
(`Create <Name>` or `Create all <N> promotions`), its Edit button posts an edit request that names no change, and the footer states the
shared Status at creation. The approval rules are the text draft's: a click is the reply
it posts. Fill and display it as the [created promotion widget](#created-promotion-widget)
says, with the `d1…` to `d<N>…` values.

```json
{
  "$comment": "Props for the draft promotions widget with three drafts (promotion-drafts-3/renderer.json); the one-, two- and three-draft templates share these props, each using its own cards. One bordered box holds a section per draft in draft order, separated by lines: the name, Discount, Applies to, Audience and Runs rows, and a muted line with the draft's other rows and its buyer-group line. Then a Create button that posts the approval reply, an Edit button and the shared status.",
  "props": {
    "subtitle": {
      "description": "`<Store> · draft, nothing is created yet`, the Store row's value.",
      "type": "string",
      "example": "Alpine B2B · draft, nothing is created yet"
    },
    "d1Name": {
      "description": "Draft 1: The draft's Name row.",
      "type": "string",
      "example": "Alpine B2B Clearance Fall 2026"
    },
    "d1Discount": {
      "description": "Draft 1: The Offer row's amount without its target (`30% off`, `$13 off each`, `$40 each`, `$90 total`, `Free`), then `, <condition row label in lowercase> <value>` when a Minimum order or Buy at least row applies (`$13 off, minimum order $300`).",
      "type": "string",
      "example": "30% off"
    },
    "d1AppliesTo": {
      "description": "Draft 1: The Offer row's target: `The whole order`, `Shipping`, or the product or category names as the Offer row joins them.",
      "type": "string",
      "example": "Pour-Over Set, Descaling Kit"
    },
    "d1Audience": {
      "description": "Draft 1: The Who can use it row's value.",
      "type": "string",
      "example": "Everyone shopping Alpine B2B"
    },
    "d1Runs": {
      "description": "Draft 1: The Dates row's value.",
      "type": "string",
      "example": "9/23/2026 12:00 AM to 11/7/2026 12:00 AM PT (45 days)"
    },
    "d1Details": {
      "description": "Draft 1: The rest of the draft's rows that apply, in draft row order, joined with ` · `: `Based on <value>`, `<Limit per order value>`, `Code <value>`, `<N> use(s) per customer`, `<N> total uses` or `Unlimited total uses`, the Combines with other promotions value, `Currency <ISO>`; then, when the draft has a buyer-group line, `. ` and that line. Never empty, since the Combines row always applies. Status at creation is the footer.",
      "type": "string",
      "example": "Not with other product promotions. To limit it to only these accounts, an admin can create a buyer group for them."
    },
    "d2Name": {
      "description": "Draft 2: The draft's Name row.",
      "type": "string",
      "example": "Alpine B2B Premium Grinder 15% Off Fall 2026"
    },
    "d2Discount": {
      "description": "Draft 2: The Offer row's amount without its target (`30% off`, `$13 off each`, `$40 each`, `$90 total`, `Free`), then `, <condition row label in lowercase> <value>` when a Minimum order or Buy at least row applies (`$13 off, minimum order $300`).",
      "type": "string",
      "example": "15% off"
    },
    "d2AppliesTo": {
      "description": "Draft 2: The Offer row's target: `The whole order`, `Shipping`, or the product or category names as the Offer row joins them.",
      "type": "string",
      "example": "Premium Grinder"
    },
    "d2Audience": {
      "description": "Draft 2: The Who can use it row's value.",
      "type": "string",
      "example": "Everyone shopping Alpine B2B"
    },
    "d2Runs": {
      "description": "Draft 2: The Dates row's value.",
      "type": "string",
      "example": "9/23/2026 12:00 AM to 11/7/2026 12:00 AM PT (45 days)"
    },
    "d2Details": {
      "description": "Draft 2: The rest of the draft's rows that apply, in draft row order, joined with ` · `: `Based on <value>`, `<Limit per order value>`, `Code <value>`, `<N> use(s) per customer`, `<N> total uses` or `Unlimited total uses`, the Combines with other promotions value, `Currency <ISO>`; then, when the draft has a buyer-group line, `. ` and that line. Never empty, since the Combines row always applies. Status at creation is the footer.",
      "type": "string",
      "example": "Not with other product promotions"
    },
    "d3Name": {
      "description": "Draft 3: The draft's Name row.",
      "type": "string",
      "example": "Alpine B2B Win-Back Fall 2026"
    },
    "d3Discount": {
      "description": "Draft 3: The Offer row's amount without its target (`30% off`, `$13 off each`, `$40 each`, `$90 total`, `Free`), then `, <condition row label in lowercase> <value>` when a Minimum order or Buy at least row applies (`$13 off, minimum order $300`).",
      "type": "string",
      "example": "$13 off, minimum order $300"
    },
    "d3AppliesTo": {
      "description": "Draft 3: The Offer row's target: `The whole order`, `Shipping`, or the product or category names as the Offer row joins them.",
      "type": "string",
      "example": "The whole order"
    },
    "d3Audience": {
      "description": "Draft 3: The Who can use it row's value.",
      "type": "string",
      "example": "Anyone shopping Alpine B2B who enters the code"
    },
    "d3Runs": {
      "description": "Draft 3: The Dates row's value.",
      "type": "string",
      "example": "9/23/2026 12:00 AM to 11/7/2026 12:00 AM PT (45 days)"
    },
    "d3Details": {
      "description": "Draft 3: The rest of the draft's rows that apply, in draft row order, joined with ` · `: `Based on <value>`, `<Limit per order value>`, `Code <value>`, `<N> use(s) per customer`, `<N> total uses` or `Unlimited total uses`, the Combines with other promotions value, `Currency <ISO>`; then, when the draft has a buyer-group line, `. ` and that line. Never empty, since the Combines row always applies. Status at creation is the footer.",
      "type": "string",
      "example": "Code WINBACK13 (suggested) · 1 use per customer · 6 total uses · Not with other order promotions. To limit it to a buyer group instead: SMB Accounts has 4 of your 6 accounts and 12 others."
    },
    "statusNote": {
      "description": "`Created as inactive` or `Created as active`, the Status at creation every draft shares.",
      "type": "string",
      "example": "Created as inactive"
    }
  }
}
```

One draft:

```json
{
  "renderer": {
    "componentOverrides": {
      "$": {
        "type": "mosaic",
        "definition": "tile/widget",
        "children": [
          {
            "definition": "tile/column",
            "attributes": {
              "gap": "xs"
            },
            "children": [
              {
                "definition": "tile/text",
                "attributes": {
                  "text": "Promotion to create",
                  "variant": "h3"
                }
              },
              {
                "definition": "tile/text",
                "attributes": {
                  "text": "{{subtitle}}",
                  "color": "muted",
                  "variant": "caption"
                }
              }
            ]
          },
          {
            "definition": "tile/container",
            "children": [
              {
                "definition": "tile/column",
                "attributes": {
                  "gap": "md"
                },
                "children": [
                  {
                    "definition": "tile/column",
                    "attributes": {
                      "gap": "sm"
                    },
                    "children": [
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "sm",
                          "align": "center",
                          "justify": "between",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/row",
                            "attributes": {
                              "gap": "sm",
                              "align": "center"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d1Name}}",
                                  "variant": "body",
                                  "weight": "semibold"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Discount",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d1Discount}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Applies to",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d1AppliesTo}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Audience",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d1Audience}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Runs",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d1Runs}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/text",
                        "attributes": {
                          "text": "{{d1Details}}",
                          "variant": "caption",
                          "color": "muted"
                        }
                      }
                    ]
                  }
                ]
              }
            ]
          },
          {
            "definition": "tile/row",
            "attributes": {
              "gap": "sm",
              "align": "center",
              "justify": "between"
            },
            "children": [
              {
                "definition": "tile/row",
                "attributes": {
                  "gap": "sm",
                  "align": "center"
                },
                "children": [
                  {
                    "definition": "tile/button",
                    "attributes": {
                      "label": "Create",
                      "variant": "primary",
                      "actions": {
                        "click": [
                          {
                            "definition": "action/sendMessage",
                            "attributes": {
                              "content": "Create {{d1Name}}"
                            }
                          }
                        ]
                      }
                    }
                  },
                  {
                    "definition": "tile/button",
                    "attributes": {
                      "label": "Edit promotion",
                      "variant": "secondary",
                      "actions": {
                        "click": [
                          {
                            "definition": "action/sendMessage",
                            "attributes": {
                              "content": "Edit the promotion"
                            }
                          }
                        ]
                      }
                    }
                  }
                ]
              },
              {
                "definition": "tile/text",
                "attributes": {
                  "text": "{{statusNote}}",
                  "variant": "caption",
                  "color": "muted"
                }
              }
            ]
          },
          {
            "definition": "tile/container",
            "attributes": {
              "variant": "footer"
            },
            "children": [
              {
                "definition": "tile/row",
                "attributes": {
                  "gap": "xs",
                  "align": "center",
                  "isWrapped": false
                },
                "children": [
                  {
                    "definition": "tile/icon",
                    "attributes": {
                      "name": "salesforce",
                      "size": "sm",
                      "alt": ""
                    }
                  },
                  {
                    "definition": "tile/text",
                    "attributes": {
                      "text": "Salesforce",
                      "variant": "caption",
                      "color": "muted"
                    }
                  }
                ]
              }
            ]
          }
        ]
      }
    }
  }
}
```

Two drafts:

```json
{
  "renderer": {
    "componentOverrides": {
      "$": {
        "type": "mosaic",
        "definition": "tile/widget",
        "children": [
          {
            "definition": "tile/column",
            "attributes": {
              "gap": "xs"
            },
            "children": [
              {
                "definition": "tile/text",
                "attributes": {
                  "text": "Promotions to create",
                  "variant": "h3"
                }
              },
              {
                "definition": "tile/text",
                "attributes": {
                  "text": "{{subtitle}}",
                  "color": "muted",
                  "variant": "caption"
                }
              }
            ]
          },
          {
            "definition": "tile/container",
            "children": [
              {
                "definition": "tile/column",
                "attributes": {
                  "gap": "md"
                },
                "children": [
                  {
                    "definition": "tile/column",
                    "attributes": {
                      "gap": "sm"
                    },
                    "children": [
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "sm",
                          "align": "center",
                          "justify": "between",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/row",
                            "attributes": {
                              "gap": "sm",
                              "align": "center"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d1Name}}",
                                  "variant": "body",
                                  "weight": "semibold"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Discount",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d1Discount}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Applies to",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d1AppliesTo}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Audience",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d1Audience}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Runs",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d1Runs}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/text",
                        "attributes": {
                          "text": "{{d1Details}}",
                          "variant": "caption",
                          "color": "muted"
                        }
                      }
                    ]
                  },
                  {
                    "definition": "tile/separator"
                  },
                  {
                    "definition": "tile/column",
                    "attributes": {
                      "gap": "sm"
                    },
                    "children": [
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "sm",
                          "align": "center",
                          "justify": "between",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/row",
                            "attributes": {
                              "gap": "sm",
                              "align": "center"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d2Name}}",
                                  "variant": "body",
                                  "weight": "semibold"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Discount",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d2Discount}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Applies to",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d2AppliesTo}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Audience",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d2Audience}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Runs",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d2Runs}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/text",
                        "attributes": {
                          "text": "{{d2Details}}",
                          "variant": "caption",
                          "color": "muted"
                        }
                      }
                    ]
                  }
                ]
              }
            ]
          },
          {
            "definition": "tile/row",
            "attributes": {
              "gap": "sm",
              "align": "center",
              "justify": "between"
            },
            "children": [
              {
                "definition": "tile/row",
                "attributes": {
                  "gap": "sm",
                  "align": "center"
                },
                "children": [
                  {
                    "definition": "tile/button",
                    "attributes": {
                      "label": "Create all 2",
                      "variant": "primary",
                      "actions": {
                        "click": [
                          {
                            "definition": "action/sendMessage",
                            "attributes": {
                              "content": "Create all 2 promotions"
                            }
                          }
                        ]
                      }
                    }
                  },
                  {
                    "definition": "tile/button",
                    "attributes": {
                      "label": "Edit promotions",
                      "variant": "secondary",
                      "actions": {
                        "click": [
                          {
                            "definition": "action/sendMessage",
                            "attributes": {
                              "content": "Edit the promotions"
                            }
                          }
                        ]
                      }
                    }
                  }
                ]
              },
              {
                "definition": "tile/text",
                "attributes": {
                  "text": "{{statusNote}}",
                  "variant": "caption",
                  "color": "muted"
                }
              }
            ]
          },
          {
            "definition": "tile/container",
            "attributes": {
              "variant": "footer"
            },
            "children": [
              {
                "definition": "tile/row",
                "attributes": {
                  "gap": "xs",
                  "align": "center",
                  "isWrapped": false
                },
                "children": [
                  {
                    "definition": "tile/icon",
                    "attributes": {
                      "name": "salesforce",
                      "size": "sm",
                      "alt": ""
                    }
                  },
                  {
                    "definition": "tile/text",
                    "attributes": {
                      "text": "Salesforce",
                      "variant": "caption",
                      "color": "muted"
                    }
                  }
                ]
              }
            ]
          }
        ]
      }
    }
  }
}
```

Three drafts:

```json
{
  "renderer": {
    "componentOverrides": {
      "$": {
        "type": "mosaic",
        "definition": "tile/widget",
        "children": [
          {
            "definition": "tile/column",
            "attributes": {
              "gap": "xs"
            },
            "children": [
              {
                "definition": "tile/text",
                "attributes": {
                  "text": "Promotions to create",
                  "variant": "h3"
                }
              },
              {
                "definition": "tile/text",
                "attributes": {
                  "text": "{{subtitle}}",
                  "color": "muted",
                  "variant": "caption"
                }
              }
            ]
          },
          {
            "definition": "tile/container",
            "children": [
              {
                "definition": "tile/column",
                "attributes": {
                  "gap": "md"
                },
                "children": [
                  {
                    "definition": "tile/column",
                    "attributes": {
                      "gap": "sm"
                    },
                    "children": [
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "sm",
                          "align": "center",
                          "justify": "between",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/row",
                            "attributes": {
                              "gap": "sm",
                              "align": "center"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d1Name}}",
                                  "variant": "body",
                                  "weight": "semibold"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Discount",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d1Discount}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Applies to",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d1AppliesTo}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Audience",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d1Audience}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Runs",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d1Runs}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/text",
                        "attributes": {
                          "text": "{{d1Details}}",
                          "variant": "caption",
                          "color": "muted"
                        }
                      }
                    ]
                  },
                  {
                    "definition": "tile/separator"
                  },
                  {
                    "definition": "tile/column",
                    "attributes": {
                      "gap": "sm"
                    },
                    "children": [
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "sm",
                          "align": "center",
                          "justify": "between",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/row",
                            "attributes": {
                              "gap": "sm",
                              "align": "center"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d2Name}}",
                                  "variant": "body",
                                  "weight": "semibold"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Discount",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d2Discount}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Applies to",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d2AppliesTo}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Audience",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d2Audience}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Runs",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d2Runs}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/text",
                        "attributes": {
                          "text": "{{d2Details}}",
                          "variant": "caption",
                          "color": "muted"
                        }
                      }
                    ]
                  },
                  {
                    "definition": "tile/separator"
                  },
                  {
                    "definition": "tile/column",
                    "attributes": {
                      "gap": "sm"
                    },
                    "children": [
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "sm",
                          "align": "center",
                          "justify": "between",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/row",
                            "attributes": {
                              "gap": "sm",
                              "align": "center"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d3Name}}",
                                  "variant": "body",
                                  "weight": "semibold"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Discount",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d3Discount}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Applies to",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d3AppliesTo}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Audience",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d3Audience}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/row",
                        "attributes": {
                          "gap": "md",
                          "align": "start",
                          "isWrapped": false
                        },
                        "children": [
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "xs"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "Runs",
                                  "variant": "caption",
                                  "color": "muted"
                                }
                              }
                            ]
                          },
                          {
                            "definition": "tile/column",
                            "attributes": {
                              "width": "stretch"
                            },
                            "children": [
                              {
                                "definition": "tile/text",
                                "attributes": {
                                  "text": "{{d3Runs}}"
                                }
                              }
                            ]
                          }
                        ]
                      },
                      {
                        "definition": "tile/text",
                        "attributes": {
                          "text": "{{d3Details}}",
                          "variant": "caption",
                          "color": "muted"
                        }
                      }
                    ]
                  }
                ]
              }
            ]
          },
          {
            "definition": "tile/row",
            "attributes": {
              "gap": "sm",
              "align": "center",
              "justify": "between"
            },
            "children": [
              {
                "definition": "tile/row",
                "attributes": {
                  "gap": "sm",
                  "align": "center"
                },
                "children": [
                  {
                    "definition": "tile/button",
                    "attributes": {
                      "label": "Create all 3",
                      "variant": "primary",
                      "actions": {
                        "click": [
                          {
                            "definition": "action/sendMessage",
                            "attributes": {
                              "content": "Create all 3 promotions"
                            }
                          }
                        ]
                      }
                    }
                  },
                  {
                    "definition": "tile/button",
                    "attributes": {
                      "label": "Edit promotions",
                      "variant": "secondary",
                      "actions": {
                        "click": [
                          {
                            "definition": "action/sendMessage",
                            "attributes": {
                              "content": "Edit the promotions"
                            }
                          }
                        ]
                      }
                    }
                  }
                ]
              },
              {
                "definition": "tile/text",
                "attributes": {
                  "text": "{{statusNote}}",
                  "variant": "caption",
                  "color": "muted"
                }
              }
            ]
          },
          {
            "definition": "tile/container",
            "attributes": {
              "variant": "footer"
            },
            "children": [
              {
                "definition": "tile/row",
                "attributes": {
                  "gap": "xs",
                  "align": "center",
                  "isWrapped": false
                },
                "children": [
                  {
                    "definition": "tile/icon",
                    "attributes": {
                      "name": "salesforce",
                      "size": "sm",
                      "alt": ""
                    }
                  },
                  {
                    "definition": "tile/text",
                    "attributes": {
                      "text": "Salesforce",
                      "variant": "caption",
                      "color": "muted"
                    }
                  }
                ]
              }
            ]
          }
        ]
      }
    }
  }
}
```
