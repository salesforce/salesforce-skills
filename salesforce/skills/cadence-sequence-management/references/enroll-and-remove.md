# Enroll and remove targets (Steps 8-9)

## Enroll targets

To put prospects into a cadence, assign **targets** (a Lead `00Q…`, Contact `003…`, or Person Account) to it. This is NOT the Connect cadence API - it's the standard **`assignTargetToSalesCadence`** invocable action. The cadence must already be **`Active`** (Step 7); assigning to a `Draft` cadence fails.

```
dispatch(method: "POST", url: "/services/data/<apiVersion>/actions/standard/assignTargetToSalesCadence",
         body: { "inputs": [ { "salesCadenceNameOrId": "[cadence Name or Id]", "targetId": "[Lead/Contact/PersonAccount Id]" } ] })
```

### Enrollment sources

If the user hasn't named a source, ask with `AskUserQuestion`: A Lead list view · A Contact list view · A report · Build the list from criteria.

**List view:**
```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT Id, Name, DeveloperName, SobjectType FROM ListView WHERE SobjectType IN ('Lead','Contact') AND Name LIKE '%[name]%'" })
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/sobjects/[SobjectType]/listviews/[listViewId]/describe")
```
The describe response includes the list view's SOQL `query`. Run it through `/query` (follow `nextRecordsUrl` for more pages). If several list views match, ask which with `AskUserQuestion`. Never offer the org-wide "All …" views (All Leads, All Open Leads, All Contacts) as options; leave them out of any list you show. If the user names one, say in one line how many people it would enroll and enroll only if they confirm.

**Report:**
```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT Id, Name, FolderName, LastRunDate FROM Report WHERE Name LIKE '%[name]%'" })
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/analytics/reports/[reportId]",
         queryParams: { "includeDetails": "true" })
```
Find the Lead ID or Contact ID column in `reportMetadata.detailColumns` and read Ids from the detail rows in `factMap`. Reports return at most 2,000 detail rows. If the report is larger (`allData` is false), say only the first 2,000 rows can be read and offer to build the list from criteria instead (the report's filters are a good starting point), so no one is silently left out. If there's no record ID column, tell the user to add "Lead ID" / "Contact ID" to the report, or offer to use criteria instead.

**Criteria:** build a SOQL query on Lead or Contact from the description, ground any custom fields first, and show the criteria in words with the count.

**Optional: save the list.** After enrolling by criteria, offer once: "Want me to save this as a report so you can reuse the list?" If yes:
```
dispatch(method: "POST", url: "/services/data/<apiVersion>/analytics/reports",
         body: { "reportMetadata": { "name": "...", "reportFormat": "TABULAR", "reportType": { "type": "LeadList" }, "detailColumns": [...], "reportFilters": [...] } })
```
(`"ContactList"` for contacts.) If it errors, report it and move on; enrollment is already done.

### Check existing enrollments

Before confirming, run one query on the resolved targets:

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT TargetId, ActionCadenceId, ActionCadence.Name FROM ActionCadenceTracker WHERE State IN ('Running','Paused') AND TargetId IN ([target Ids])" })
```

- **Already in this cadence** (`ActionCadenceId` = this cadence): skip. List each by name: "Skipped because they're already in [Cadence]."
- **In other cadences:** don't skip; enroll as normal. Add a one-line note per person in the confirmation, e.g. "Adam Mercer is also running in [Other Cadence]." This is information only, not a skip.

### Enroll API

**Input fields** (per object in the `inputs` array):
- `salesCadenceNameOrId` *(required)* - the cadence Name or Id (`77C…`).
- `targetId` *(required)* - the Id of the Lead, Contact, or Person Account to enroll.
- `userId` *(optional)* - the user who will work the cadence for this target; defaults to the running user.
- `startStepNameOrId` *(optional)* - the step where this target should start; defaults to the first step.
- `relatedToId` *(optional)* - a related record Id; only works if `OpportunityAttributionPref` is enabled.

**Enrolling a list of targets - one call, multiple `inputs`.** To assign several targets, send multiple objects in the `inputs` array in a single dispatch (each is an independent assignment, so they can even target different cadences):

```
dispatch(method: "POST", url: "/services/data/<apiVersion>/actions/standard/assignTargetToSalesCadence",
         body: { "inputs": [
           { "salesCadenceNameOrId": "[cadenceId]", "targetId": "[targetId 1]" },
           { "salesCadenceNameOrId": "[cadenceId]", "targetId": "[targetId 2]" }
         ] })
```

- **Enroll at most 200 targets per request.** If the user asks for more, say that the limit is 200 and ask them to narrow the set (for example, by a filter or a smaller list) before you enroll anyone. Don't split a larger set across several calls.
- If you have selection criteria instead of explicit Ids ("enroll all leads where Product Interest = API"), first SOQL-query the matching records with `LIMIT 201` to get their Ids (201 rows means the set is over the 200 limit), **show the user the list and count for confirmation**, then assign the confirmed Ids. Enrolling live prospects into active outreach is a write - keep it behind the propose → confirm gate, and never enroll a broader set than the user approved.

**Response & verify.** The action returns one result object per input; assert **`isSuccess: true`** on each (a failed assignment carries a message in `errors`). Then confirm the enrollments landed by querying the tracker - each enrolled target gets an `ActionCadenceTracker` in `Running` state:

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT Id, TargetId, State, toLabel(State) StateLabel FROM ActionCadenceTracker WHERE ActionCadenceId = '[cadenceId]'" })
```

```
✅ Enrolled [N] target(s) into [Cadence Name]: [names/Ids] - all [StateLabel, e.g. Running].
```

Report any input whose `isSuccess` was false with the exact error, and don't claim an enrollment that didn't confirm in the tracker.

### Failed enrollments

For any result with `isSuccess: false`:
- **The person is running in another cadence:** name the person and the other cadence: "This may be because they're already in [Other Cadence]. If your org doesn't allow people in multiple cadences, an admin can turn on Assign Targets To Multiple Cadences in Setup, and then I can retry." Offer to retry once the setting is on, or to remove them from the other cadence first (see "Remove targets"), with confirmation. Never change org settings. If the user says the setting is already on, or a retry after turning it on still fails, treat it as the next case.
- **Any other failure:** report the exact Salesforce error per person. Don't guess the cause; suggest checking the person's record or asking an admin.

CSV upload is out of scope; if asked, suggest a list view or report instead.

## Remove targets

To take prospects out of a cadence, use the standard **`removeTargetFromSalesCadence`** invocable action - the counterpart to Step 8. Removal does NOT delete the enrollment; it **completes** the target's `ActionCadenceTracker` (moves it to `State: Complete` with a reason/disposition), so the record stays for reporting.

```
dispatch(method: "POST", url: "/services/data/<apiVersion>/actions/standard/removeTargetFromSalesCadence",
         body: { "inputs": [ { "completionReasonCode": "ManuallyRemoved", "targetId": "[Lead/Contact/PersonAccount Id]" } ] })
```

**Input fields** (per object in the `inputs` array):
- `completionReasonCode` *(required)* - the disposition reason. Allowed value: **`"ManuallyRemoved"`** (the only accepted code for a manual remove).
- **One of `targetId` or `actionCadenceTrackerId` is required:**
  - `targetId` - the Lead/Contact/Person Account Id; removes that target's enrollment(s) in the cadence.
  - `actionCadenceTrackerId` - the specific `ActionCadenceTracker` Id (`0qB…`) to complete. Use this when a target is enrolled more than once, or when you already have the tracker Id from the Step 8 verify query, to remove exactly one enrollment.
- `completionDisposition` *(optional)* - a richer outcome recorded on the tracker. Allowed values: `"Success"`, `"Customer Engaged"`, `"Customer Connected"`, `"Contact Later"`, `"No Response"`, `"Not Interested"`, `"Disqualified"`, `"Bad Data"`, `"Duplicate"`. Set this when the user gives a reason ("remove her, she's not interested" → `"Not Interested"`).
- `shouldApplyUserContext` *(optional, boolean)* - when true, removes only trackers owned by the running user.
- `relatedToId` / `relatedToAttributionType` *(optional)* - only work if `OpportunityAttributionPref` is enabled; `relatedToAttributionType` allows `"Activation"`, `"Maturation"`, `"Collected"`, `"CollectionAdvancement"`.

**Removing a list of targets - one call, multiple `inputs`.** Send multiple objects in the `inputs` array; each needs its own `completionReasonCode`. **Remove at most 200 targets/trackers per request.** If the user asks for more, say that the limit is 200 and ask them to narrow the set before you remove anyone. Don't split a larger set across several calls.

```
dispatch(method: "POST", url: "/services/data/<apiVersion>/actions/standard/removeTargetFromSalesCadence",
         body: { "inputs": [
           { "completionReasonCode": "ManuallyRemoved", "targetId": "[targetId 1]" },
           { "completionReasonCode": "ManuallyRemoved", "targetId": "[targetId 2]" }
         ] })
```

Removing prospects from live outreach is a write - keep it behind the propose → confirm gate. Confirm which targets (and, if by criteria, show the list + count) before removing, and never remove more than the user approved.

**Response & verify.** The action returns one result per input; assert **`isSuccess: true`** on each. Then confirm removal by re-querying the tracker - a removed target's tracker reads `State: Complete` with `CompletionReason: ManuallyRemoved` (not gone from the query):

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT Id, TargetId, State, toLabel(State) StateLabel, CompletionReason, toLabel(CompletionReason) CompletionReasonLabel, CompletionDisposition FROM ActionCadenceTracker WHERE ActionCadenceId = '[cadenceId]'" })
```

```
✅ Removed [N] target(s) from [Cadence Name]: [names/Ids] - trackers now [StateLabel] ([CompletionReasonLabel]), e.g. Complete (ManuallyRemoved).
```

Report any input whose `isSuccess` was false with the exact error, and don't claim a removal that didn't land as `Complete` in the tracker.
