# A/B testing call and email steps

Used from Steps 3-6 of the cadence skill when a step has, or the rep wants, variants (`HasVariant = true`).

Sales Engagement can **A/B test** a call or email step: the step runs two or more content **variants** (different templates) split across targets by percentage, so the rep can see which message performs better. Each variant is an **`ActionCadenceStepVariant`** record (child of `ActionCadenceStep`), and a step that has variants reads **`ActionCadenceStep.HasVariant = true`**.

**This skill CAN create and edit variants - through the cadence Connect API, by embedding a `variants` array in the step.** Do NOT try to insert `ActionCadenceStepVariant` directly: a `POST /sobjects/ActionCadenceStepVariant` is blocked at the platform level (`CANNOT_INSERT_UPDATE_ACTIVATE_ENTITY: entity type cannot be inserted` - the object's REST describe reports every field `createable: false`, which reflects *how* it's created, not *whether* it can be). Variants are created only through the cadence upsert pipeline. On the step object, add a top-level **`variants`** array (NOT `stepVariants` - that 400s with `JSON_PARSER_ERROR: Unrecognized field`; and it is a top-level step field, not a `stepAttributes` key). Each entry is `{ "templateId": "...", "splitPercentage": <number> }`:

```json
{
  "stepName": "b1000000-0002-4002-8002-000000000002",
  "stepTitle": "Intro email (A/B test)",
  "type": "SendAnEmail",
  "parentStepName": "RootNode",
  "stepAttributes": { "scheduledDaysUntilStart": 0, "scheduledStartTimeInMinutes": 600 },
  "variants": [
    { "templateId": "00Xxx0000004AaaEAM", "splitPercentage": 50 },
    { "templateId": "00Xxx0000004BbbEAM", "splitPercentage": 50 }
  ]
}
```

- **A variant-bearing step omits `stepAttributes.templateId`** - the templates come from the `variants` entries instead of a single step template. Splits should sum to 100.
- Email steps split `EmailTemplate` variants; `MakeACall` steps split `CallTemplate` (Call Script) variants. All variants on a step must be the same template type as the step.
- **Requires the org setting** "Allow Email Template and Call Script Variant Testing in Cadences" (`HighVelocitySales.orgHasTemplateTestingEnabled`). If it's off, the variants are dropped/rejected - tell the rep to enable it in Sales Engagement setup, then retry.
- **Works on both create and update.** On a **create** (`POST .../connect/sales/cadences`), include `variants` in the step from the start. On an **update** (`PUT .../connect/sales/cadences/{id}`), the `variants` array on a step is authoritative and replaces that step's variants - carry forward the existing variants (from the query below) plus any change; a variant-bearing step sent without `variants` clears the A/B test. As with `stepAttributes.templateId`, `variants` is dropped on `Root`/`Wait` steps.

**Detect and report** existing A/B tests. When reading a cadence's steps (Step 2 / Step 6), a step with `HasVariant = true` is A/B-tested; pull its variants to show the rep what's being split (and to carry them forward on an update):

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT Id, ActionCadenceStepId, Type, TemplateId, SplitPercentage FROM ActionCadenceStepVariant WHERE ActionCadenceStepId = '[stepId]'" })
```

(`TemplateId` is the variant's `EmailTemplate`/`CallTemplate`; `SplitPercentage` is its allocation.) On an **update**, read a variant-bearing step's variants first and re-send them in the step's `variants` array, or the test is cleared.

**Check the org setting before offering.** Treat Template Testing as on if this returns a row:

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT Id FROM ActionCadenceStep WHERE HasVariant = true LIMIT 1" })
```

- **Row returned:** offer A/B as the Step 4 option line for an intro or follow-up email or call (e.g. "Want me to A/B test the intro email (50/50)?"). On yes, build the split directly rather than pointing the rep to the UI. The default split is 50/50; use the split the rep names (e.g. 70/30). Creating a variant needs a second template for the B version; scan/create it the same way as any step template (see "Attaching templates").
- **No row:** don't offer A/B on your own; it stays in the advanced features menu. If the rep asks for it, say: "A/B testing needs a Sales Engagement setting. In Setup, open **Sales Engagement Settings** > **Automate** tab and turn on **Allow Email Template and Call Script Variant Testing in Cadences**. If you don't have Setup access, ask your Salesforce admin." Offer to continue without A/B for now, and add variants only after the rep confirms the setting is on. If a write is still rejected for this reason, report the error plainly. Never change org settings.

Example create body:

```json
{
  "name": "Enterprise Outbound - New Logo",
  "description": "3-touch outbound for net-new enterprise accounts",
  "folderId": "[folderId]",
  "cadences": [
    {
      "isMainCadence": true,
      "subCadenceName": null,
      "steps": [
        { "stepName": "RootNode", "type": "Root" },
        {
          "stepName": "6c20891d-464b-4906-baeb-ea3252313188",
          "stepTitle": "Intro call",
          "type": "MakeACall",
          "parentStepName": "RootNode",
          "stepAttributes": { "scheduledDaysUntilStart": 0, "scheduledStartTimeInMinutes": 600, "templateId": "0Wuxx0000004AbcCAE" }
        },
        {
          "stepName": "7d31902e-575c-5a17-cbfc-fb4363424299",
          "stepTitle": "Follow-up email (A/B test)",
          "type": "SendAnEmail",
          "parentStepName": "6c20891d-464b-4906-baeb-ea3252313188",
          "stepAttributes": { "scheduledDaysUntilStart": 2, "scheduledStartTimeInMinutes": 1200 },
          "variants": [
            { "templateId": "00Xxx0000004DefEAM", "splitPercentage": 50 },
            { "templateId": "00Xxx0000004GhiEAM", "splitPercentage": 50 }
          ]
        }
      ]
    }
  ]
}
```

Note how a single `templateId` sits **inside `stepAttributes`** (the call step here, a `CallTemplate`/Call Script, `0Wu…`) - never as a top-level step field; omit it on steps that need no template. A **variant-bearing** step (the email step here) instead carries a top-level **`variants`** array and NO `stepAttributes.templateId` - the split templates replace the single one (see "A/B testing call and email steps").
