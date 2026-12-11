# Create the Brief and Campaign (preview → org check → write on approval)

Read this file only when the user asks to create the campaign, in any words ("set it up", "go ahead and build it"), or clicks "Create brief & campaign". The SKILL.md rules still apply. Reuse the plan already read this session (steps 2–4 — do not read them again); with no plan yet, read only steps 2, 3 and 4a (4a member counts in the next round) with the step 6 reads, and skip the other step 4 reads.

**Write rules.**
- **Write only on an approved preview.** Write **only** after the user approves the exact step 6 preview **and** the step 7 org check passes.
- **The only writes** are: create a `Brief`, create a `Campaign`, and `PATCH` the `Campaign.BriefId` link (with `BusinessUnitId` only in the 8c link repair) — each through `dispatch(method: "POST"|"PATCH", ...)`. Never send, publish, activate a flow or submit an approval.
- **The "Approve & create" click is the approval.** Its message, or a plain yes to the preview, approves the exact preview: run 8a–8d in that turn, and never ask for approval again in chat. A **not confirmed** preview (step 6) cannot be approved: on a yes to it, create nothing and say what is still missing. "Revise" or any change to the fields is not an approval; show a new preview.
- **Never a second campaign with the same name.** The new Campaign `Name` never equals the plan's found campaign or any name the step 2 duplicate check matched. When the user asks for a new campaign next to a found one, propose a different name and run the step 2 duplicate check for it in the step 6 turn; a match → propose another name.
- **Plain words when something fails.** When a step 6 read or a step 8 write fails, say what could not be done and what the user can do, in plain words: never an error code, API text, field API name or Id. Name the org only by its `Organization.Name`.
- **`BusinessUnitId` is optional schema.** Put it in a Brief or Campaign preview and write only when that object's step 6 field read lists `BusinessUnitId` with `createable` true. If the BusinessUnitId field is not present, omit it from the preview and write; that is not an error. When it is createable, its value is required: Salesforce rejects the Brief link on a Campaign without a business unit.

**Brief fields.** Take the required and default fields from the step 6 Brief reads (do not hardcode them). `Brief` marks `Name` and `IsConversational` required. `TargetAudience` holds only the chosen 4a audience's name, source and member count ("<list name> (existing list, <n> members)"); add no other notes. With no audience (no matching list or segment), leave it empty and say the audience still needs to be built; never invent an audience.

**Keep the requested goal.** `PrimaryGoal`, `PrimaryKpi`, `PrimaryCtas` and `KeyMessage` all serve the outcome the request names. Use the KPI and call to action the request gives. For one it leaves out, use one that measures or asks for that outcome. Do not move to a later funnel stage that the request did not make its outcome. For example, "aimed at free-trial sign-ups" gets the KPI "free-trial sign-ups" and the call to action "Start a free trial", and no trial-to-paid, upgrade or retention goal. A request whose outcome is upgrades or conversion to paid gets that goal.

**Business unit and brand.** Only with a createable `BusinessUnitId`, read the active business units in the next turn, with the step 6 picklist reads (`BusinessUnit` has **no** `Name` field — use `MasterLabel`), and use one unit for the Brief and the Campaign:
- **One** → use it.
- **Several** → unless the user already named one that exactly matches a `MasterLabel`, ask which to use, and stop. When the host offers a multiple-choice question tool and it takes one option per `MasterLabel`, ask with it; otherwise, or when it fails, list each `MasterLabel` as a bulleted list. Once the user answers, go on to the preview; never pick one yourself.
- **None** → say a business unit is needed to create and link them, and stop.
```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
  queryParams: { "q": "SELECT Id, DeveloperName, MasterLabel, Status FROM BusinessUnit WHERE Status = 'Active'" })
```

Only when the Brief carries a brand, resolve its name:
```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
  queryParams: { "q": "SELECT Id, Name, ContentTypeFullyQualifiedName FROM ManagedContent WHERE Id = '<Brief.BrandId>'" })
```

# 6. Preview the writes (before any write)

**Field reads.** Send these three in one turn with the brand lookup and the step 7 org identity. Each reads one object's field flags only, so it stays small; never read the create defaults or the full object info of `Brief`, `Campaign` or `CampaignMember` (each is too large to read whole):
```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/graphql",
  queryParams: { "queryInput": "{\"query\":\"query { uiapi { objectInfos(apiNames: [\\\"Brief\\\"]) { ApiName defaultRecordTypeId fields { ApiName label dataType required createable updateable } } } }\"}" })
```
```
dispatch_readonly(method: "GET", url: "/services/data/v65.0/graphql",
  queryParams: { "queryInput": "{\"query\":\"query { uiapi { objectInfos(apiNames: [\\\"Campaign\\\"]) { ApiName defaultRecordTypeId fields { ApiName label dataType required createable updateable } } } }\"}" })
```
```
dispatch_readonly(method: "GET", url: "/services/data/v65.0/graphql",
  queryParams: { "queryInput": "{\"query\":\"query { uiapi { objectInfos(apiNames: [\\\"CampaignMember\\\"]) { ApiName defaultRecordTypeId recordTypeInfos { recordTypeId available master } } } }\"}" })
```
The Brief read uses `<apiVersion>`, because at `v65.0` it does not list `IsConversational`, `PrimaryGoal`, `PrimaryKpi`, `PrimaryCtas`, `Status` or `UsageType`. Send it only at `<apiVersion>`. When it fails, never send it at `v65.0` or at another version. The Campaign and CampaignMember reads stay on `v65.0`.

**Layout reads.** In the same turn, read the running user's create layout of the Brief and the Campaign. Salesforce checks a create against this layout: a field the layout marks required must have a value, even when the field reads say it is not required (`CurrencyIsoCode` in an org with several currencies), and a field it shows as read-only cannot be sent.
```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/ui-api/layout/Brief",
  queryParams: { "mode": "Create", "layoutType": "Full" })
```
```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/ui-api/layout/Campaign",
  queryParams: { "mode": "Create", "layoutType": "Full" })
```
Each `sections[].layoutRows[].layoutItems[]` entry names its fields in `layoutComponents[].apiName`, for each component whose `componentType` is "Field" (skip all other components). An item with `required` true and `editableForNew` true makes its fields **layout-required**. An item with `editableForNew` false makes its fields **layout read-only**.

**Picklist reads.** In the next turn (with the business unit read, when it applies), read the picklist values of the Brief and the Campaign for each one's `defaultRecordTypeId`:
```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/ui-api/object-info/Brief/picklist-values/<Brief defaultRecordTypeId>")
```
```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/ui-api/object-info/Campaign/picklist-values/<Campaign defaultRecordTypeId>")
```
**Defaults.** Each value must be one of its picklist's `values`:
- Campaign `Status` and `Type` are their picklist `defaultValue`. With no default, `Status` is "Planned" and `Type` stays empty and is left out of the preview.
- Brief `Status` is its picklist `defaultValue`, or "Draft" with no default; `UsageType` is "Campaign".
- The Campaign is inactive and owned by the running user: say so in the preview; 8b sends `IsActive` false and no `OwnerId` (Salesforce sets the owner).

**Required fields.** Each field the field reads mark `required` and `createable`, and each layout-required field, needs a value in the preview, except a checkbox (`BOOLEAN`: do not send it, Salesforce sets false; 8a and 8b still send `IsConversational` and `IsActive`) and the Campaign `OwnerId`; never ask for or send `RecordTypeId` (Salesforce sets it). A layout-required field that the field read does not list as `createable` cannot be filled here, as for a required lookup (below). A required field that is not in the lists below goes on its record's tab, under its `label`, and in the 8a or 8b body, under its `ApiName`: a picklist with a `defaultValue` takes it; any other field, once the user gives its value (a picklist value must be one of its picklist's `values`). A required lookup (`REFERENCE`) that is not in the lists cannot be filled here: the preview stays not confirmed, and the callout names the field by its `label` and says it can only be set in Salesforce, so the brief and campaign must be created there. Never ask for an Id, and create nothing.

**Layout read-only fields.** Never send a layout read-only field. A field the layout does not list is not layout read-only. When the preview would set an optional one (for example the brand, `Type` or the budget), leave it out of the preview and the write, and say on its record's tab, under its `label`, that it can only be set in Salesforce after the create. A required field, or a field that the 8a or 8b body always sends, that is layout read-only cannot be filled here, as for a required lookup (above).

Show the exact proposed `Brief` (`Name`, `PrimaryGoal`, `PrimaryKpi`, `PrimaryCtas`, `TargetAudience`, `KeyMessage`, `BrandId`, `UsageType`, `Status`, plus `BusinessUnitId` only when schema-supported) and `Campaign` (`Name`, `StartDate`, `EndDate`, `BudgetedCost`, `Type` when set, `Status`, plus `BusinessUnitId` only when schema-supported), linked to the brief via `BriefId`. Render it as the draft card (**Widget**, below) or the text fallback. With a createable `BusinessUnitId`, the preview always names the chosen business unit; never show "Not set". **Do not write until the user approves this preview.**

**When the fields cannot be confirmed.** The preview is **not confirmed** when a Brief or Campaign field, layout or picklist read fails (a status other than 200, a GraphQL `errors` list that is not empty, or no `objectInfos`, `fields` or `defaultRecordTypeId`, or a layout with no `sections`), or comes back cut short or saved elsewhere instead of whole; when the Brief read does not list each of `Name`, `PrimaryGoal`, `PrimaryKpi`, `PrimaryCtas`, `TargetAudience`, `KeyMessage`, `UsageType`, `Status` and `IsConversational` as `createable`; when a default is not one of its picklist's values; or when a required field has no value. Then:
- Do not send the read again in this turn, and never use another read in its place.
- Show the draft card in its **not confirmed** state (**Widget**, below): what could be read, and the callout naming in plain words what is missing, by `label`: each record whose details could not be checked, each required field with no value (ask the user for it; a lookup cannot be filled here, as above), and each value the org does not allow (its tab lists the allowed values as a `ul`, to choose from).
- Offer no "Approve & create" button, and never write from this preview, even when the user approves it in chat.
- A "Try again" message is a new request: send the step 6 field and layout reads once more, then the picklist reads in the next turn, as above. A value the user gives or chooses is a change: show a new preview.

A failed `CampaignMember` read only drops the record type suggestion: say it could not be checked.

**`CampaignMemberRecordTypeId` — suggest, never silently fill.** From the `CampaignMember` field read, suggest its `defaultRecordTypeId` only when it is a real record type (`recordTypeInfos` lists it as `available` and not `master`). For the master type (`012000000000000AAA`), say so and omit the field. Show a suggestion in the preview as **suggested**, for the user to accept or change. Write it only when the user accepts it or gives their own value.

# 7. Verify the target org (hard gate before the first write)

Read the org identity **once per session**, in the step 6 turn, and reuse it for every later write. A `200` proves connectivity, not which org you are in, so the preview names the org: approving the preview confirms the target. Never write to an unconfirmed org; if the user questions the org, stop.
```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
  queryParams: { "q": "SELECT Id, Name FROM Organization" })
```

# 8. Writes — on approval only

All calls run as the authenticated user (gated by `UnifiedMarketing.userCanManageUMACampaigns`). Add `"BusinessUnitId": "<buId>"` to 8a or 8b only when that object's step 6 field read lists it as createable; otherwise omit the property. Add each required field that step 6 added (its default or the user's value) to its record's body, under its `ApiName`.

**8a — Create the Brief** (add `"BrandId": "<brandId>"` **only** when the Brief carries a brand, and `"TargetAudience"` only when it has an audience; never send a property as null or empty):
```
dispatch(method: "POST", url: "/services/data/<apiVersion>/sobjects/Brief",
  body: { "Name": "<name>", "PrimaryGoal": "<goal>", "PrimaryKpi": "<kpi>", "PrimaryCtas": "<ctas>", "TargetAudience": "<audience>", "KeyMessage": "<message>", "UsageType": "Campaign", "Status": "<status>", "IsConversational": false })
```

**8b — Create the Campaign** (add `"CampaignMemberRecordTypeId": "<recordTypeId>"` **only** when the user accepted the step 6 suggestion or gave their own; omit `Type` when the preview leaves it empty):
```
dispatch(method: "POST", url: "/services/data/<apiVersion>/sobjects/Campaign",
  body: { "Name": "<name>", "StartDate": "<start>", "EndDate": "<end>", "BudgetedCost": <budget>, "Type": "<type>", "Status": "<status>", "IsActive": false })
```

**8c — Link the Campaign to the Brief:**
```
dispatch(method: "PATCH", url: "/services/data/<apiVersion>/sobjects/Campaign/<campaignId>",
  body: { "BriefId": "<briefId>" })
```

**8d — Verify the link before claiming completion.** The writes are not atomic: a 2xx on 8a or 8b does not prove the link. Re-read the Campaign:
```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
  queryParams: { "q": "SELECT Id, Name, BriefId, BusinessUnitId, LastModifiedDate FROM Campaign WHERE Id = '<campaignId>'" })
```
Report a linked plan **only** when `BriefId` equals the brief's Id.

**Partial-save reconciliation.** Never retry from the top — that duplicates records:
- **8a or 8b is rejected for named fields** (a `400` whose error lists `fields`: Salesforce requires a field the step 6 reads did not show, or does not let this user set one) → never send the same body again. After 8b, the Brief exists: keep its Id, as below. Show the draft card in its **not confirmed** state: the callout names each listed field by its step 6 field read `label` (never its API name; a field that read does not list is "another field"), asks for each missing value, and says a field that cannot be set here (as in step 6) must be set in Salesforce. A value the user gives is a change: show a new preview; on its approval, resume at the rejected stage (8a, or 8b with the existing Brief).
- **8a fails for any other reason** → nothing was created. Report the failure; stop.
- **8b fails for any other reason** → the Brief exists without a campaign. Report the Brief by name and the failed stage (keep its Id for the retry; do not show it); on retry, reuse its Id and resume at 8b.
- **8c fails, or 8d shows `BriefId` null/mismatched** → both records exist, **not linked**. After a failed 8c, run 8d first. Report both and the failed link; on retry, re-run only 8c, then 8d.
- **8c link repair** — the Campaign already exists without a business unit (for example, from an earlier run), so 8c failed and 8d shows `BusinessUnitId` null. When the step 6 Campaign field read and the step 7 org identity were not read in this session, read them first. Repair only when the Campaign field read marks `BusinessUnitId` `updateable`; when that read fails, say the business unit could not be checked and stop; when it is not updateable, report the failed link and stop. Read the active units and pick one as in **Business unit and brand** (several → ask, and wait). Show the repair (the Campaign, the unit, the brief) and wait for approval. Then send 8c with `"BusinessUnitId": "<buId>"` added to the body and the header `"If-Unmodified-Since": "<8d LastModifiedDate as an RFC 7231 GMT date, e.g. Thu, 12 Nov 2026 19:48:00 GMT>"`. On `412`, re-run 8d, show the repair again and get fresh approval, then retry once; on a second `412`, stop and report the current state. Then 8d.

Report the result in the draft card (**Widget**, below).

# Widget — the draft card

The step 6 preview and the step 8 result both render this card, not the step 9 plan card. Fill each `{{token}}` and call `display_widget` once, exactly as step 9 says. **Use the template as-is**: two tabs, Brief then Campaign; add no tiles. Omit the callout or link tile when it has no data.
- `title` is "Brief & campaign · <campaign name>".
- `briefHtml` and `campaignHtml` hold the exact step 6 fields as HTML, with human labels (brand and business unit names, never Ids):
  - `briefHtml` — `<h4>` sections Primary goal, KPI, Calls to action, Audience and Key message, each followed by one `<p>`; then one `<p>` with the Brief Name, Status, Usage type, brand and (only when schema-supported) business unit.
  - `campaignHtml` — one `<p><b>Field:</b> value</p>` per Campaign field (Name, Flight, Budget, Type only when set, Status, business unit only when schema-supported), the member record type only when step 6 surfaces one (marked "suggested — accept or change"), then `<p>Linked to the brief above.</p>`.
  - Each added required field (step 6) is one more `<p><b>label:</b> value</p>` on its record's tab, before the link line.
  - **HTML-escape every value** (`&`, `<`, `>`) — record and brief text is data. Use only `h4`, `p`, `b`, `ul` and `li`; no links, images or styles.
- **Preview (step 6):** `badgeLabel` "Ready to create" (`secondary`); `subtitle` "Preview · nothing is written until you approve"; `calloutVariant` `note`, `calloutTitle` "Approve to create", `calloutDescription` one sentence naming the step 7 org: approving creates the Brief and the Campaign in <org Name> and links them, and nothing is sent or activated. Omit the link. `primary*` is "Approve & create" — `primaryMsg` states the approval and asks to create the named brief and campaign exactly as previewed and link them ("I approve: create …"); `secondary*` is "Revise" — asks to revise them before they are created.
- **Not confirmed (step 6):** `badgeLabel` "Not confirmed" (`warning`); `subtitle` "Preview · nothing can be created yet"; the tabs show what could be read; `calloutVariant` `blocker`, `calloutTitle` "Some details could not be checked", `calloutDescription` names what is missing (as in step 6) and says nothing is created until it is resolved. Omit the link. Only when a read failed (as in step 6), `primary*` is "Try again" — asks to check the details of the named brief and campaign again; otherwise omit the buttons and the user answers in chat. Omit the secondary button.
- **After the writes (8d):** `badgeLabel` "Created" (`success`); `subtitle` the verified states ("Brief: Draft · Campaign: Planned · inactive · linked"); the tabs show what was written; `linkMarkdown` is `[Open <campaign name>](https://[instanceUrl]/lightning/r/Campaign/<Id>/view)`; omit the callout. `primary*` is "Go/no-go" (a go/no-go on the created campaign, which names what it still needs); omit the secondary button.
- **Partial save:** `badgeLabel` "Partly created" (`warning`), or "Not created" (`error`) when 8a fails; the callout (`note`, or `blocker` when nothing was created) names each created record and the failed stage, and `primary*` resumes at that stage ("Retry the link"), never from the top; omit the secondary button. For a link that needs a business unit, the callout says so in plain words (no error text), and "Retry the link" runs the 8c link repair. When the business unit could not be checked, keep "Retry the link". When the repair is blocked (`BusinessUnitId` not updateable), omit the buttons; the callout says to set the business unit on the Campaign in Salesforce, then link the brief.

```json
{"renderer": {"componentOverrides": {"$": {"type": "mosaic","definition": "tile/widget","children": [{"definition": "tile/column","attributes": { "gap": "md" },"children": [{"definition": "tile/column","attributes": { "gap": "xs" },"children": [{"definition": "tile/row","attributes": { "justify": "between", "align": "center", "isWrapped": true },"children": [{"definition": "tile/text","attributes": { "text": "{{title}}", "variant": "h3", "weight": "semibold" }},{"definition": "tile/badge","attributes": { "label": "{{badgeLabel}}", "variant": "{{badgeVariant}}" }}]},{"definition": "tile/text","attributes": { "text": "{{subtitle}}", "color": "muted" }}]},{"definition": "tile/tabSet","attributes": { "variant": "line", "defaultValue": "brief" },"children": [{"definition": "tile/tab","attributes": { "title": "Brief", "value": "brief" },"children": [{"definition": "tile/richText","attributes": { "source": "{{briefHtml}}" }}]},{"definition": "tile/tab","attributes": { "title": "Campaign", "value": "campaign" },"children": [{"definition": "tile/richText","attributes": { "source": "{{campaignHtml}}" }}]}]},{"definition": "tile/callout","attributes": { "variant": "{{calloutVariant}}", "title": "{{calloutTitle}}", "description": "{{calloutDescription}}" }},{"definition": "tile/markdown","attributes": { "source": "{{linkMarkdown}}" }},{"definition": "tile/row","attributes": { "gap": "sm", "align": "center", "isWrapped": true },"children": [{"definition": "tile/button","attributes": {"label": "{{primaryLabel}}","variant": "primary","actions": {"click": [{"definition": "action/sendMessage","attributes": { "content": "{{primaryMsg}}" }}]}}},{"definition": "tile/button","attributes": {"label": "{{secondaryLabel}}","variant": "secondary","actions": {"click": [{"definition": "action/sendMessage","attributes": { "content": "{{secondaryMsg}}" }}]}}}]}]}]}}}}
```
