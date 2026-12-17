# Less-common step types and step timing

Used from Steps 3 and 4 of the cadence skill. Timing, due date, and lock rules referred to as "see above" are in the main skill's Step 3, "Timing".

- [Cadence Link, LinkedIn, and Screen Flow steps](#cadence-link-linkedin-and-screen-flow-steps)
- [Explaining step timing](#explaining-step-timing)

## Cadence Link, LinkedIn, and Screen Flow steps

- **`DaisyChain` (the builder UI's "Cadence Link" - hands the target off to another cadence, ending this one for them) - needs a grounding check and strict placement that no other step type needs.**
  - **Field contract:** a `stepTitle` (name it "Cadence Link" to match the builder's own convention) and `stepAttributes.chainedCadenceId` - the target cadence's Id. **Required**; an empty `chainedCadenceId` is rejected. No `stepComments`, no `templateId`.
  - **Ground the target cadence before drafting - don't let the rep pick blind.** Query `SELECT Id, Name, State, Type FROM ActionCadence WHERE Id = '[targetCadenceId]'`. The write is rejected unless **`State = 'Active'`**, **`Type = 'Standard'`** (a special-purpose cadence, e.g. the org's Einstein SDR cadence, can't be a DaisyChain target), and the Id isn't the cadence being drafted/updated itself (no self-chain). Check these before proposing the step - if any fails, tell the rep which check failed and why, instead of drafting a step that will be rejected on write.
  - **Placement the server enforces - validate before drafting:**
    - **Must be the last step on its track.** Nothing can follow it. If the rep wants more outreach after the hand-off, that belongs in the target cadence, not appended after the DaisyChain step.
    - **Can't be the only step, or the first step, on the main track.** A DaisyChain step is only allowed as a track's first step when its parent is a `SubRoot` (i.e., it's the first step of a Positive/Negative branch). On the main track, it needs at least one ordinary step before it.
  - Timing and due date/lock work the same as Call/Email/Task (see above).
  - **State the runtime effect plainly in the proposal:** the prospect leaves this cadence and starts the chained one - name the target cadence so the rep knows exactly what happens.
- **`LinkedInMail` / `LinkedInConnection` (LinkedIn Sales Navigator outreach) - gated by an org setting; no dedicated `stepAttributes`.**
  - **Field contract:** a `stepTitle` only. For `LinkedInMail` (a Sales Navigator InMail), `stepAttributes.stepComments` (same as `CreateTask`) can carry the rep's message or talking points when they give one. `LinkedInConnection` (a connection request) carries no content at all - `stepTitle` only, no `stepComments`.
  - **Org gate:** both require the "Use LinkedIn Sales Navigator with Cadences" setting on in Sales Engagement setup. This skill can't read that setting, so **try the LinkedIn type first** - draft LinkedIn outreach as `LinkedInConnection` / `LinkedInMail`, never as a `CreateTask` up front.
  - **If the write rejects it**, nothing was saved (`isSuccess: false`, `cadenceId: null`). The response puts the error under `cadenceErrors`, not on the step: `Unknown_Error` with "The setting Use LinkedIn Sales Navigator with Cadences must be on in Sales Engagement setup when creating or running a cadence with a LinkedIn step." (some orgs return `RequiredLinkedInOrgPrefNotFound` instead). Treat either, or any error naming that setting, as this case. Tell the rep: "This org doesn't have LinkedIn Sales Navigator turned on for cadences, so [step] can't be a LinkedIn step. An admin can turn it on in Sales Engagement setup. Want me to make it a task instead (e.g. 'Send LinkedIn connection request', with your message as its instructions)?" On yes, swap each LinkedIn step for a `CreateTask` with the same title, timing, and message (in `stepAttributes.stepComments`), then show the revised proposal and confirm before writing again. Don't switch to a task silently.
  - Timing and due date/lock work the same as Call/Email/Task (see above).
- **`PlatformScreenFlow` (launches a Screen Flow as a cadence step) - needs a flow reference and is gated by an org permission.**
  - **Field contract:** a `stepTitle` and `stepAttributes.screenFlowReference` - the target Screen Flow's identifying name. **Required** on this step type; no `stepComments`, no `templateId`.
  - **Ground the flow before drafting - check it, don't just ask.** Query `FlowDefinitionView` by the name the rep gave you, rather than fabricating or reusing the Flow's internal Id:
    ```
    dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
             queryParams: { "q": "SELECT Id, DurableId, ApiName, Label, ProcessType, ActiveVersionId FROM FlowDefinitionView WHERE ApiName = '[escapedName]' LIMIT 1" })
    ```
    - **No row** - the name doesn't exist as given. Tell the rep it didn't resolve and ask them to check it against Flow Builder, rather than sending a guess that will be rejected on write.
    - **Row found but `ProcessType` isn't `ActionCadenceStepFlow`** - the flow exists but isn't built as a cadence step flow, so the write will reject it with an invalid-reference/process-type error even though the name is spelled right. Tell the rep the flow needs to be built/saved as that type - this skill can't convert it.
    - **Row found with `ProcessType = 'ActionCadenceStepFlow'`** - grounded; use `ApiName` as `screenFlowReference` and proceed without further confirmation.
    Put the grounded (or best-known candidate) name in `templateBody` either way, so the widget's detail panel matches what's in `screenFlowReference` instead of showing "No flow set" for a step that already has one.
  - **Org gate:** requires the "Allow Platform Screen Flow Cadence Step" setting on. If it's off, expect a rejection naming that setting - tell the rep to turn it on in Sales Engagement setup.
  - Timing and due date/lock work the same as Call/Email/Task (see above).

## Explaining step timing

The stored `scheduledDaysUntilStart` is the number of days since the previous step - the same number Cadence Builder shows as "Start this step: N Days After." The Step 4 table shows the running **"Day N"** total since enrollment, computed by adding up those gaps (main skill, Step 3, "Day N vs. the stored gap"). When the rep cross-checks in Cadence Builder, list each step's gap next to its Day N so the two line up.

Also worth knowing: each step only starts once the prior one actually completes. Calls and manual (non-auto-send) emails wait on the rep to act, so a step worked late pushes every later step's "Day N" out correspondingly - "Day N" is the earliest the step can fire, not a guaranteed date.

**Say none of this by default** - not as a caption on the table or widget, not as a standing note after creating or updating a cadence. Explain only when the rep asks about the numbers, step timing, time zones, or business hours, or says the timing looks wrong: cover the two ways of counting, how a late step pushes later ones back, the assignee's local time, and the business-hours shift, in plain words - list each step's gap (what Cadence Builder shows) alongside its "Day N" total.
