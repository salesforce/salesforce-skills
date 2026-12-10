# Auto-enroll on entry criteria (Step 10)

- [Three things to confirm with the user](#three-things-to-confirm-with-the-user-before-building---always-ask)
- [Build the Flow (Tooling API)](#build-the-flow-tooling-api)
- [Propose, then activate](#propose-then-activate)
- [Verify](#verify)

Steps 8-9 enroll/remove **specific** targets on demand. To enroll prospects **automatically** whenever they match a set of criteria (e.g. "auto-enroll every new Website lead interested in API into this cadence"), you build a **record-triggered Flow** that watches an object and calls the same `assignTargetToSalesCadence` action (Step 8) for each matching record. Cadences have no built-in entry criteria, so this Flow *is* the entry criteria. Automated actions can also be used to auto-enroll, but they are currently only available in the Salesforce Lightning UI.

**The cadence must be `Active` (Step 7) before the Flow can enroll into it.** A Flow that assigns to a `Draft` cadence will fire but the assign action fails. Confirm/activate first.

## Three things to confirm with the user before building - always ask

Do not guess these. A record-triggered Flow fires on live records, so pin down all three, then propose (Step 4-style) before writing:

1. **Which object** the Flow watches - **Lead, Contact, or Person Account**. This is the record type whose creation/update should trigger enrollment; it must match the kind of target the cadence enrolls. Ask explicitly - don't assume Lead.
2. **Which trigger** - fire on record **create**, record **update**, or **both**:
   - Create only → `recordTriggerType: "Create"` (enroll brand-new records that match).
   - Update only → `recordTriggerType: "Update"` (enroll records that *become* matching, e.g. Status changes to a value).
   - Both → `recordTriggerType: "CreateAndUpdate"` (the common choice - catches new matches and records edited into matching).
3. **The entry conditions** - the exact field criteria a record must meet to enroll (e.g. `Status = "Open - Not Contacted"`, `LeadSource = "Website"`, `Region != "APAC"`). Ask for the fields, operators, and values, and whether they combine with AND or OR. If the user gives a **relative-time condition** (e.g. "more than 36 hours since conversion"), that cannot be a plain entry filter - use a **scheduled path** (see below).

Confirm the object, trigger, and conditions back to the user in words before building the Flow.

## Build the Flow (Tooling API)

A Flow is two Tooling objects: the **`Flow`** (the version, holding the definition) and the **`FlowDefinition`** (the container that tracks which version is active). Creating the `Flow` auto-creates its `FlowDefinition`.

**1. Create the Flow version** (lands in `Draft`). Map each confirmed condition to a `start.filters` entry; the `actionCalls` element invokes `assignTargetToSalesCadence` with `targetId` bound to `$Record.Id` and the cadence Id hard-coded:

```
dispatch(method: "POST", url: "/services/data/<apiVersion>/tooling/sobjects/Flow",
         body: {
           "FullName": "Auto_Enroll_[CadenceDeveloperName]",
           "Metadata": {
             "apiVersion": 63,
             "label": "Auto Enroll - [Cadence Name]",
             "description": "Auto-enroll matching [Object]s into the [Cadence Name] cadence",
             "processType": "AutoLaunchedFlow",
             "status": "Draft",
             "processMetadataValues": [
               { "name": "CanvasMode", "value": { "stringValue": "AUTO_LAYOUT_CANVAS" } }
             ],
             "start": {
               "locationX": 50, "locationY": 0,
               "object": "Lead",
               "triggerType": "RecordAfterSave",
               "recordTriggerType": "CreateAndUpdate",
               "filterLogic": "and",
               "filters": [
                 { "field": "Status", "operator": "EqualTo", "value": { "stringValue": "Open - Not Contacted" } }
               ],
               "connector": { "targetReference": "Enroll_In_Cadence" }
             },
             "actionCalls": [
               {
                 "name": "Enroll_In_Cadence", "label": "Enroll In Cadence",
                 "locationX": 176, "locationY": 288,
                 "actionName": "assignTargetToSalesCadence",
                 "actionType": "assignTargetToSalesCadence",
                 "flowTransactionModel": "CurrentTransaction",
                 "inputParameters": [
                   { "name": "salesCadenceNameOrId", "value": { "stringValue": "[cadenceId]" } },
                   { "name": "targetId", "value": { "elementReference": "$Record.Id" } }
                 ]
               }
             ]
           }
         })
```

Structural rules the Tooling API enforces - follow them exactly:
- **`locationX`/`locationY` are required on `start` AND on every element** (`actionCalls`, decisions, etc.). Omitting them on `start` 400s with `FIELD_INTEGRITY_EXCEPTION "Required field is missing: locationX"`.
- **Auto-layout canvas.** Include the flow-level `processMetadataValues` stamp `{ "name": "CanvasMode", "value": { "stringValue": "AUTO_LAYOUT_CANVAS" } }`. Without it Flow Builder opens an API-created Flow in the free-form canvas (a floating "Run Immediately" pill above a lone terminal action, no connector lines, no End node); with it the Flow renders in the modern auto-layout canvas (dotted grid, `+` connectors, an explicit End node auto-drawn from the action's null connector) matching how the UI builds them. It changes rendering only, not runtime behavior - the trigger, filters, and action are identical either way.
- **`triggerType: "RecordAfterSave"`** for an after-save record-triggered Flow (enrollment should run after the record is committed). `recordTriggerType` is `"Create"`, `"Update"`, or `"CreateAndUpdate"` per the user's answer to #2.
- **`object`** is the API name of the confirmed object (`"Lead"`, `"Contact"`, or `"Account"` for a Person Account).
- **`filterLogic`** is `"and"` / `"or"` (or a custom expression like `"1 AND (2 OR 3)"`); each `filters` entry is `{ field, operator, value }`. `operator` values include `EqualTo`, `NotEqualTo`, `GreaterThan`, `LessThan`, `IsNull`, `Contains`, etc. Wrap the value by type - `stringValue`, `numberValue`, `booleanValue`.
- The **cadence Id** goes in the action's `salesCadenceNameOrId` input as a `stringValue`; the **target** is `{ "elementReference": "$Record.Id" }` so each triggering record enrolls itself.
- The POST returns the new **`Flow` version Id** (`301…`) in `id`. It is `Draft` until activated.

**Relative-time criteria → scheduled path.** A condition like "36+ hours after conversion" is not an entry filter - it's a **scheduled path** on the Flow: add a `scheduledPaths` entry under `start` offset from the datetime field (e.g. `offsetNumber: 36, offsetUnit: "Hours", timeSource` the conversion field), and hang the `assignTargetToSalesCadence` action off that path's connector instead of the immediate one. Entry filters still gate *which* records get scheduled. Confirm the datetime field and offset with the user.

## Propose, then activate

- **Propose (Step 4 contract).** Before writing, show the user: the object watched, the trigger (create/update/both), each entry condition in plain words, and the target cadence - e.g. *"I'll create a record-triggered Flow on **Lead** that fires on **create or update**, and enrolls any Lead where **Status = Open - Not Contacted AND LeadSource = Website** into **[Cadence]**. Want me to set it up, or change anything first?"*. Wait for an explicit yes. Building automation over live records is a write - never create the Flow without confirmation.
- **Find the auto-created `FlowDefinition`:**

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/tooling/query",
         queryParams: { "q": "SELECT Id, DeveloperName, ActiveVersionId, LatestVersionId FROM FlowDefinition WHERE DeveloperName = 'Auto_Enroll_[CadenceDeveloperName]'" })
```

- **Activate** by PATCHing the `FlowDefinition`'s `Metadata.activeVersionNumber` to the version number (usually `1` for the first version). Returns `204`:

```
dispatch(method: "PATCH", url: "/services/data/<apiVersion>/tooling/sobjects/FlowDefinition/[flowDefinitionId]",
         body: { "Metadata": { "activeVersionNumber": 1 } })
```

To **deactivate/pause** the automation, PATCH `activeVersionNumber` to `null`.

**Editing an existing auto-enroll Flow → deactivate, delete, recreate.** A Flow version is immutable once it has been activated: a PATCH to an active `Flow` 400s with `INVALID_STATUS "The version of the flow you're updating was active and can't be overwritten"`, and re-POSTing the same `FullName` while a version exists 400s with `DUPLICATE_VALUE "...for Flow version is not unique"` - the Tooling API does not mint a new version for you. So to change a live auto-enroll Flow (e.g. add the transition-only guard below, adjust criteria):
1. **Verify the flow was created by this skill for this cadence** before changing anything. Read the version the `FlowDefinition` points to (`ActiveVersionId`, or `LatestVersionId` when nothing is active):

   ```
   dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/tooling/sobjects/Flow/[flowVersionId]")
   ```

   It's this skill's Flow only when **both** hold: its `FullName` / `DeveloperName` is `Auto_Enroll_[CadenceDeveloperName]`, and its `Metadata.actionCalls` has exactly one `assignTargetToSalesCadence` call whose `salesCadenceNameOrId` is this cadence's Id. If either fails, don't deactivate or delete it: tell the rep the Flow wasn't built by this skill (name it), and suggest changing it in Flow Builder. Delete it only if the rep then names that exact Flow and says to replace it.
2. **Keep the full `Metadata` from that read** as the recovery copy, before any write. Don't trim it.
3. **Deactivate** the definition - PATCH `FlowDefinition.Metadata.activeVersionNumber` to `null`.
4. **Delete** the old version - `dispatch(method: "DELETE", url: "/services/data/<apiVersion>/tooling/sobjects/Flow/[flowVersionId]")`. Deleting the sole version cascades the `FlowDefinition` away too.
5. **Recreate** the Flow fresh (POST) with the new metadata, then re-activate (PATCH `activeVersionNumber: 1`). The `Flow`/`FlowDefinition` **Ids change** as a result - re-read the `FlowDefinition` Id after recreating; don't reuse the old one. The `DeveloperName` and behavior stay the same.
6. **If the POST or the activation fails, restore the old Flow.** POST the recovery copy under the same `FullName` (its `Metadata` with `status` set to `"Draft"`), then PATCH `activeVersionNumber: 1`. Tell the rep the change failed and the old automation is back, with the server's error. If the restore also fails, say plainly that the auto-enroll Flow is gone and nothing is enrolling, and give the old criteria in words so it can be rebuilt.

**Re-enrollment guard (transition-only).** A `CreateAndUpdate` Flow with a plain filter re-fires its action on *every* save while the record still matches (e.g. any edit to an already-NYC Lead). To enroll only when a record **newly** meets the criteria - on create if already matching, or on the update that *transitions* it into matching - set **`doesRequireRecordChangedToMeetCriteria: true`** on the `start` element. This is the declarative "only when a record is changed to meet the requirements" option. Prefer it whenever the criteria describe a state a record enters (a status becomes X, a city becomes NYC) rather than a one-time create-time attribute; it prevents duplicate enroll attempts on unrelated edits.

## Verify

Confirm the Flow is active - and, if you can safely trigger it, that it enrolls:

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/tooling/query",
         queryParams: { "q": "SELECT Id, DeveloperName, ActiveVersionId FROM FlowDefinition WHERE DeveloperName = 'Auto_Enroll_[CadenceDeveloperName]'" })
```

`ActiveVersionId` should now be populated (matching the `301…` version Id). A newly-created-or-edited record matching the criteria gets an `ActionCadenceTracker` in `Running` state on the target cadence (same tracker query as Step 8) - that's the proof the automation fired.

Once verified, write the Library `enroll-rule` event (SKILL.md, Step 4 `ARGS` table) with the `301…` Flow version Id as `rule.flowId`, so the Library's Entry rules line links to the Flow in Flow Builder.

```
✅ Auto-enroll active: [Object] records matching [conditions] now enroll into [Cadence Name] on [create/update/both].
Flow: [link to the Flow] · Cadence: [link to the ActionCadence]
```

If `ActiveVersionId` is null after the PATCH, activation didn't take - report what came back rather than claiming the automation is live.
