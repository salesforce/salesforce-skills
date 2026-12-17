# Update an existing cadence

Used from Steps 2 and 5 of the cadence skill. The update PUT replaces the whole definition, so read everything you will carry forward first.

- [Read the current definition](#read-the-current-definition)
- [Write the update](#write-the-update)
- [Safety check before writing](#safety-check-before-writing)

## Read the current definition

For an **update**, always read the target cadence's current steps before drafting - the update replaces the definition, so you must carry forward the steps you intend to keep:

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT Id, StepName, StepTitle, StepComments, Type, TypeDetail, ParentStepName, SubCadenceName, ScheduledDaysUntilStart, ScheduledStartTimeInMinutes, ScheduledStartDelayInMinutes, ScheduledDaysUntilDue, IsScheduledDueDateLocked, TemplateId, ChainedCadenceId, ScreenFlowReference, MessageType, HasVariant, IsThreaded, BranchDefaultStepName, GoToStepName, GoToStepIntervalInMinutes, GoToStepIterationLimit FROM ActionCadenceStep WHERE ActionCadenceId = '[cadenceId]'" })
```

Also read the cadence row itself (it goes in `cadence.json`, see "Safety check" below):

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT Id, Name, State, Description, FolderId FROM ActionCadence WHERE Id = '[cadenceId]'" })
```

**Re-validate a `DaisyChain` step's target before carrying it forward.** `ChainedCadenceId` round-trips like any other `stepAttributes` field, but the target cadence's own state can have changed since this step was created - re-run the grounding check (`SELECT Id, Name, State, Type FROM ActionCadence WHERE Id = '[ChainedCadenceId]'`) and confirm it's still `Active` and `Type = 'Standard'` before re-sending it. If the target cadence was deleted, deactivated, or retyped, tell the rep and ask what to do (point it at a different cadence, or remove the step) rather than re-sending a stale Id that will be rejected.

**Block before drafting if any step reads back `Type = "Wait"`.** `Wait` is deprecated - this skill never creates one, but a cadence built before the deprecation may still have one. An update can't safely carry it forward (it needs `WaitTimeInSeconds`, a field this skill no longer selects or maps) and must not silently drop or convert it either. If the read above returns any `Wait` step, stop: tell the rep the cadence has a deprecated Wait step and can't be updated through this skill - they'll need to rebuild it in the builder UI, or create a new cadence instead. Do not proceed to the rules read or the body build. `cadence_update.py build` also refuses at this point (see "Safety check before writing").

**Read every field the PUT round-trips, or you will silently erase it.** The update is full-replacement (Step 5): any field you omit on a retained step is *cleared*, not left unchanged. So the read above must SELECT every column that maps to a body field - a narrower `SELECT` (e.g. just `Id, StepName, Type`) means you rebuild each step missing its timing, template, and branch state, and the PUT wipes those. Map the queried columns back into the step body like this (a column that is null/0 for a step is simply omitted from that step's body):

| Query column | Body field | Notes |
|---|---|---|
| `Id` | `id` | required on retained steps (id-matching) |
| `StepName` | `stepName` | `"RootNode"` on Root; the literal `subCadenceName` on a SubRoot; a UUID otherwise |
| `StepTitle` | `stepTitle` | omit on Root; on a SubRoot it's required and equals the `subCadenceName` |
| `StepComments` | `stepAttributes.stepComments` | inside `stepAttributes` - a top-level `stepComments` is rejected as an unrecognized field. `CreateTask` and `LinkedInMail` steps only - the rep's instructions for the task, or the InMail's message/talking points; omitting it clears them |
| `Type` | `type` | |
| `ParentStepName` | `parentStepName` | omit on Root |
| `SubCadenceName` | `subCadenceName` | branch anchor identity (SubRoot) |
| `ScheduledDaysUntilStart` / `ScheduledStartTimeInMinutes` | `stepAttributes.scheduledDaysUntilStart` / `.scheduledStartTimeInMinutes` | the timing pair - carry both or neither. `ScheduledDaysUntilStart` is days since the **previous step**, not since enrollment: convert it to Day N before showing it to the rep, and convert the rep's Day N back to a gap before writing it (main skill, Step 3, "Day N vs. the stored gap") |
| `ScheduledStartDelayInMinutes` | `stepAttributes.scheduledStartDelayInMinutes` | |
| `ScheduledDaysUntilDue` | `stepAttributes.scheduledDaysUntilDue` | due date - **send `-1` (no due date) and any `N`**; `0` and null both mean "On start date of step", so either can be omitted. Omitting `-1` or `N` resets the step to the start date. Call, email, auto-send email, task, and Cadence Link steps only |
| `IsScheduledDueDateLocked` | `stepAttributes.isScheduledDueDateLocked` | send `true` when it's `true`; omitting it unlocks the due date. Same step types as the due date |
| `TemplateId` | `stepAttributes.templateId` | email/call template binding - **the field most often lost** |
| `ChainedCadenceId` | `stepAttributes.chainedCadenceId` | `DaisyChain` steps only - the target cadence's Id. **Required** on this step type; re-validate the target is still `Active` and `Type = 'Standard'` before re-sending it (see "Re-validate a DaisyChain step's target" above) |
| `ScreenFlowReference` | `stepAttributes.screenFlowReference` | `PlatformScreenFlow` steps only - the flow's identifying name, as shown in Flow Builder. **Required** on this step type; an unrecognized reference is rejected by name |
| `IsThreaded` | `stepAttributes.isThreaded` | email steps only. Send `true` to keep the email in the same thread as the earlier one; omitting it clears threading |
| `GoToStepName` / `BranchDefaultStepName` / `GoToStepIntervalInMinutes` / `GoToStepIterationLimit` | branch routing | preserve as-is on branching steps |
| `HasVariant = true` | `variants` | **not** a column - re-read `ActionCadenceStepVariant` (query in `ab-testing.md`) and carry the array; a variant step sent without `variants` clears the A/B test |

`ActionCadenceStep` has **no `SortOrder` or `Branch` column** (querying them 400s with `INVALID_FIELD`); order is the `ParentStepName` chain, and each step's track is its `SubCadenceName` (null on the main track).

**Read the rules too.** `rules` (Root exit criteria, SubRoot branch-entry criteria) aren't step columns. An omitted `rules` array clears them on the PUT, so read them and carry them forward:

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT ActionCadenceStep.StepName, RuleName, RuleType, GlobalEventType, (SELECT RuleConditionName, Value FROM ActionCadenceRuleConditions) FROM ActionCadenceRule WHERE ActionCadenceStep.ActionCadenceId = '[cadenceId]'" })
```

Rebuild each rule on the step whose `StepName` matches:

- **Root** (`RuleType = RootStep`): one rule per row, `{ "ruleName": RuleName, "globalEventType": GlobalEventType }`.
- **SubRoot** (`RuleType = SubRootStep`): one rule `{ "ruleName": RuleName, "ruleConditions": [ { "ruleConditionName": RuleConditionName, "value": Value }, ... ] }`.

The rows also return `Resource` / `Operator` values on conditions. Don't send them; the server works them out from each `value`.

## Write the update

**Update replace semantics - critical:** the PUT replaces the cadence definition. For an existing step, include its `id`; the API matches steps by `id`. A step sent without an `id` is treated as brand-new. For a step with an `id`, any field you omit is interpreted as a request to clear that field - so send the full set of fields each retained step should keep, built from the Step 2 read, then apply changes on top. Never send a partial step. **This applies to `variants` too:** a variant-bearing step (`HasVariant = true`) sent without its `variants` array clears the A/B test - re-read its variants (query in `ab-testing.md`) and re-send them, then apply any change. It also applies to **tracks**: a branch track left out of `cadences` is deleted with all its steps.

**Changing a step's type** (e.g. email → call, or `SendAnEmail` ↔ `AutoSendAnEmail`): remove the old step and add a new one. Omit the old step, add the new step without an `id` under a new UUID `stepName`, and re-point the next step's `parentStepName` to it. Carry `isThreaded` forward on email steps, and tell the rep the old step's history stays with the old step.

**Inserting or removing steps around a `DaisyChain` step - keep it last, and off the main track's front.** A DaisyChain step must stay the last step on its track, and can't become the only or first step on the main track (first-step is only legal when its parent is a `SubRoot`). If an edit would add a step after an existing DaisyChain step, or would remove everything ahead of one on the main track, stop and tell the rep rather than sending a body the server will reject.

**Re-check numbered template series on any insert, move, or removal.** An insert landing between two existing steps is exactly where a numbered series (e.g. "First/Second/Third Follow Up") goes stale - the new step's position may no longer match the order word on its attached template, or an existing step's position shifted under it. Re-run the check in `templates.md`, "Keep numbered series in order", on the steps you're carrying forward or re-ordering: for a clear series, ask with `AskUserQuestion` (Shift templates so the series stays in order (Recommended) / Keep the templates as they are / Use a new purpose-named template for the new step); for a possible series, add one clause to the templates bullet instead of asking. Each shifted step's `stepAttributes.templateId` goes in `approved.json`'s `changed`.

**Update body fields.** An update body carries the same shape as a create:
- **Do NOT put `cadenceId` in the body.** The cadence is identified only by the `[cadenceId]` in the URL path. Sending `cadenceId` as a top-level body field 400s with `JSON_PARSER_ERROR "Unrecognized field cadenceId"`. Likewise `cadenceVersion` is not required - a successful update omits it entirely.
- Each retained step carries its `id` (the `ActionCadenceStep` Id from the Step 2 read); a step with no `id` is added as new. In the example below the first three steps carry `id`s (retained) and the fourth omits it (newly added).

Example update body (PUT to `.../connect/sales/cadences/77Cxx0000004CKKEA2` - the cadence Id is in the path, not the body):

```json
{
  "name": "BMW New Customer Outreach",
  "folderId": "00Dxx0074MwoPiC",
  "cadences": [
    {
      "isMainCadence": true,
      "steps": [
        {
          "id": "8C8xx0000004CIiCAM",
          "stepName": "RootNode",
          "type": "Root"
        },
        {
          "id": "8C8xx0000004CIjCAM",
          "stepName": "f1a2b3c4-0001-4001-8001-000000000001",
          "stepTitle": "Intro Call",
          "type": "MakeACall",
          "parentStepName": "RootNode"
        },
        {
          "id": "8C8xx0000004CIkCAM",
          "stepName": "f1a2b3c4-0002-4002-8002-000000000002",
          "stepTitle": "Welcome Email - New Lineup",
          "type": "SendAnEmail",
          "parentStepName": "f1a2b3c4-0001-4001-8001-000000000001",
          "stepAttributes": {
            "scheduledDaysUntilStart": 1,
            "scheduledStartTimeInMinutes": 600
          }
        },
        {
          "stepName": "f1a2b3c4-0003-4003-8003-000000000003",
          "stepTitle": "Nurture Email - Test Drive Invite",
          "type": "SendAnEmail",
          "parentStepName": "f1a2b3c4-0002-4002-8002-000000000002",
          "stepAttributes": {
            "scheduledDaysUntilStart": 3,
            "scheduledStartTimeInMinutes": 600
          }
        }
      ]
    }
  ]
}
```

## Safety check before writing

The rebuild above is manual; a missed field or an unintended change silently ships as a clear on the PUT. Run it through `cadence_update.py` (in this skill's directory, beside `library.py` - never retype it) before writing. If `<skill dir>/cadence_update.py` doesn't exist (e.g. in Cowork's sandbox), find it once with `ls /sessions/*/mnt/.remote-plugins/*/skills/cadence-sequence-management/cadence_update.py` and use that directory for the rest of the conversation. Keep its scratch files in this conversation's private working folder (the scratchpad, else the outputs folder), never `/tmp`, and run it with `python3 -I`. Run steps 1-4 **before showing the Step 4 proposal**, not only before the write: the proposal's "nothing else changes" is only true once `apply` (or `check`) prints `OK`, so never say it otherwise. If the rep changes the proposal, edit `changes.json` and re-run `apply` before showing the revision; run `check` once more right before the PUT.

**When the script can't run** (no `python3`, or no shell to run it), never build or send this update by hand. Tell the rep: *"I can't safely check this kind of change here, so I won't save it. You can make it in Cadence Builder, or I can create a new cadence with the change instead."* A small edit (SKILL.md, "Small edits - fast path") doesn't use the script, so it still works.

1. **Save each read verbatim, one file per query, right after it returns.** Paste the whole `dispatch_readonly` response as returned (the `{"status_code", "body": {"records": [...]}}` envelope is fine) into `cadence.json` (the cadence's `Id, Name, State, Description, FolderId` row), `steps.json` (the step query above), `rules.json` (the rules query), and, only when a step has `HasVariant = true`, `variants.json` (the variant query in `ab-testing.md`). Don't restructure, trim, or merge the rows: every column, including nulls and each record's `attributes`, must stay as returned. `build-raw` stops with `BLOCKED: steps ... are not the query response's records as returned` when a step row is missing a queried column or `attributes` - re-copy that response and re-run, never hand-build the body.
2. **Build the base body**: `python3 -I <skill dir>/cadence_update.py build-raw cadence.json steps.json rules.json [variants*.json ...] > base_body.json` (one variants file per variant step). If any step has `Type = "Wait"`, it exits nonzero with `BLOCKED: cadence has a deprecated Wait step - cannot update` and prints nothing to stdout - stop and tell the rep (see "Block before drafting" above); do not hand-build the body as a workaround. Otherwise, anything it can't map prints to stderr: `AT RISK` (e.g. an incomplete timing pair it filled with a default) goes in the proposal's callout for confirmation; `BLOCK` (a variant step whose variants weren't read) must be resolved - re-read and re-run - before continuing. (The older combined form, `build current.json`, still works.)
3. **Describe the approved changes in `changes.json`** and let the script apply them:

   ```json
   {"cadence": {"description": "..."},
    "steps": {"<stepId>": {"day": 7, "stepTitle": "...", "stepAttributes.templateId": "...", "stepAttributes.scheduledStartTimeInMinutes": 540}}}
   ```

   `day` is the step's absolute day as the rep sees it ("Day 7"). The API stores each step's gap from the step before it, so `apply` recomputes the gaps for the whole track. Steps not named keep their own absolute day. Supported step keys: `day`, `stepTitle`, `stepComments` (written to `stepAttributes.stepComments`), and any `stepAttributes.<key>`; supported cadence keys: `name`, `description`, `folderId`.
4. **Apply and check**: `python3 -I <skill dir>/cadence_update.py apply base_body.json changes.json`. It writes `new_body.json` and `approved.json`, prints one `CHANGE:` line per change (including every gap it recomputed), then runs the check. Only write the PUT when it prints `OK`. Use the `CHANGE:` lines for the proposal's before/after; if one surprises you, fix `changes.json` or go back to the rep.

   **Inserting, removing, or retyping a step** isn't covered by `apply`. For those, edit a copy of `base_body.json` into `new_body.json` programmatically (never by retyping the whole body): retained steps keep their `id`; a new step has no `id` and a new UUID `stepName`; re-point the next step's `parentStepName`; a step-type change is delete-old + add-new (old step's history stays with the old step, per "Changing a step's type" above). Then write `approved.json` by hand - `{"removedStepIds": [...], "removedTracks": [...], "addedStepNames": [...], "addedTracks": [...], "changed": {"<stepId>": ["stepAttributes.scheduledDaysUntilStart", ...]}, "cadenceFieldsChanged": [...]}` - and run `python3 -I <skill dir>/cadence_update.py check base_body.json new_body.json approved.json` until it prints `OK`.
5. **Extra caution** in the proposal's callout when the cadence is `Active` with `ActiveTargets > 0`, or has running A/B tests - an update there affects live outreach, not just a draft.
6. **Write**, then verify (Step 6 of the main skill).
