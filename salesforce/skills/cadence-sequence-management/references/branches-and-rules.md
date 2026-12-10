# Exit rules and branch tracks

Used from Step 3 of the cadence skill whenever the cadence has an exit rule or a Positive / Negative track, and for any update to a cadence that has them.

- [Rules: exit criteria (Root) and branch entry (SubRoot)](#rules-exit-criteria-root-and-branch-entry-subroot)
- [Branch tracks (Positive / Negative)](#branch-tracks-positive--negative)

## Rules: exit criteria (Root) and branch entry (SubRoot)

A cadence always runs its **main track, starting at `RootNode`**. A `rules` array reacts to prospect behavior (a reply, a bounce, a call outcome), and **where the array sits changes what it does**:

- **`rules` on the `"Root"` step = EXIT criteria.** They **end the target's run** when the event fires, e.g. stop sending once the prospect replies. Root rules don't route to steps; they end the run.
- **`rules` on a `"SubRoot"` step = ENTRY criteria for a branch track.** When the event fires, the target leaves the main track and jumps to that track's first step.
- **Ordinary action steps carry no `rules`.**

The two places use **different rule shapes**. Mixing them up is the most common branch failure:

| Where | Shape | Logic |
|---|---|---|
| Root (exit) | one rule per event: `{ "ruleName": "<UUID>", "globalEventType": "EmailReply" }` | rules are ANDed with each other |
| SubRoot (branch entry) | **exactly one** rule holding a `ruleConditions` array: `{ "ruleName": "<UUID>", "ruleConditions": [ { "ruleConditionName": "<UUID>", "value": "EmailReply" }, ... ] }` | conditions are ORed: any one of them sends the target onto the track |

`globalEventType` is **only** for Root rules; the server rejects it on a SubRoot. Don't send `resource` or `operator` on a condition; the server works them out from each `value`.

**Root exit events** (`globalEventType`):

| API value | Meaning |
|-----------|---------|
| `EmailReply` | Prospect replied |
| `EmailHardBounce` | Hard bounce |
| `EmailSoftBounce` | Soft bounce |
| `EmailOutOfOffice` | Out-of-office reply |
| `CallMeaningfulConnect` | Meaningful connect |
| `CallNotInterested` | Not interested |
| `CallUnqualified` | Unqualified |
| `CallLeftVoicemail` | Left voicemail |
| `CallCallBackLater` | Call back later |

`EmailOpen` and `EmailLinkClick` can't be exit events. The server rejects them on Root ("The value specified for field GlobalEventType … is not valid for the Root step type"). They can only start a branch track (see "Branch tracks" below), so a request like "stop when they click the link" needs a track, not an exit rule.

When a user says **"email bounce"** (unqualified), it means **both** bounce types - create two Root rules, one for `EmailHardBounce` and one for `EmailSoftBounce` (each with its own `ruleName`). Only narrow to a single type when the user explicitly says "hard bounce" or "soft bounce".

Example - a Root rule as an **exit criterion** (the target completes the cadence if the prospect replies), while the action steps run the main chain:

```json
{
  "steps": [
    {
      "stepName": "RootNode",
      "type": "Root",
      "rules": [
        { "ruleName": "f47ac10b-58cc-4adf-a567-0e02b2cdsefa", "globalEventType": "EmailReply" }
      ]
    },
    {
      "stepName": "6c20891d-464b-4906-baeb-ea3252313188",
      "stepTitle": "Intro call",
      "type": "MakeACall",
      "parentStepName": "RootNode",
      "stepAttributes": { "scheduledDaysUntilStart": 0, "scheduledStartTimeInMinutes": 600 }
    },
    {
      "stepName": "7d31902e-575c-5a17-cbfc-fb4363424299",
      "stepTitle": "Send agenda",
      "type": "SendAnEmail",
      "parentStepName": "6c20891d-464b-4906-baeb-ea3252313188",
      "stepAttributes": { "scheduledStartDelayInMinutes": 30 }
    }
  ]
}
```

To send *different follow-up* on an event instead of ending the run, use a branch track.

## Branch tracks (Positive / Negative)

A branch track is its own entry in the top-level `cadences` array, next to the main cadence. The main cadence has `isMainCadence: true` and `subCadenceName: null`. Each branch track has `isMainCadence: false` and a `subCadenceName`. Its first step is a `"SubRoot"` whose `stepName` is the literal `subCadenceName` (the SubRoot is to its track what `RootNode` is to the main cadence). The track's steps chain off the SubRoot via `parentStepName`, with UUID `stepName`s as usual.

Rules the Builder and the server enforce - follow them exactly:

- **Name tracks exactly `"Positive"` or `"Negative"`.** These are the only names the Cadence Builder draws. The API accepts any name (e.g. `"InterestedTrack"`), but the Builder silently drops a track with any other name, so the rep can't see or edit it. Use `"Positive"` for good outcomes (reply, meaningful connect, link click) and `"Negative"` for bad ones (not interested, unqualified). The rep can rename tracks only in words; the API names stay `Positive` / `Negative`.
- **At most two tracks:** one `Positive`, one `Negative`. If the rep asks for more, explain the limit and help them merge outcomes into the two tracks, since one track can listen for several events.
- **The SubRoot step** has `stepName` **and** `stepTitle` both set to the `subCadenceName` (`"Positive"` / `"Negative"`; a missing `stepTitle` is rejected), and exactly one rule with at least one `ruleConditions` entry (shape above).
- **Every track needs at least one step after its SubRoot.** An empty track is rejected.
- **Allowed entry events** (a condition's `value`). The upsert accepts more values than activation does, so use only these, or the cadence saves but can't be activated:

  | API value | Meaning | Channel |
  |---|---|---|
  | `EmailReply` | Prospect replied | email |
  | `EmailOpen` | Prospect opened the email | email |
  | `EmailLinkClick` | Prospect clicked a tracked link | email |
  | `CallMeaningfulConnect` | Meaningful connect | call |
  | `CallNotInterested` | Not interested | call |
  | `CallUnqualified` | Unqualified | call |
  | `CallLeftVoicemail` | Left voicemail | call |
  | `CallCallBackLater` | Call back later | call |

  Bounces and out-of-office can't start a track. Use them as Root exit rules instead. One track can mix email and call events.
- **Call events need call disposition categories.** Every `Call…` value above (and the same values as Root exit events) only works when the org has call disposition categories set up. The write does **not** reject them when it doesn't: the condition saves (`Resource = CallDispositionCategory`), nothing can trigger it, and Cadence Builder freezes when the rep opens the track. Run the `CallDispositionCategory` check in the main skill (Step 3, "Call-outcome events need call dispositions set up") before proposing any call event.
- **Each event appears only once.** The same value can't be on both tracks, and it can't also be a Root exit event (`SubCadenceDuplicateRuleError`). In particular, a Root `EmailReply` exit plus an `EmailReply` track won't save. Ask the rep which they want: end the run on reply, or move to a reply track.
- **The channel must exist outside the track.** An email event needs at least one email step on another track (usually the main track), and a call event needs a call step (`SubCadenceUnableToBranchError`). The prospect can only trigger the event from a step they've already been sent.
- **Runtime behavior (state it in the proposal).** When an event matches, the target leaves the main track and starts the track's first step, and the open main-track step is closed. The first matching track wins. A target enters each track at most once.

Example - the main track ends on a hard bounce; a reply or meaningful connect goes to `Positive`; not interested goes to `Negative`:

```json
{
  "name": "Enterprise Outbound - Branching",
  "folderId": "00Dxx0074MwoPiC",
  "cadences": [
    {
      "isMainCadence": true,
      "subCadenceName": null,
      "steps": [
        {
          "stepName": "RootNode",
          "type": "Root",
          "rules": [
            { "ruleName": "a0000000-0000-4000-8000-000000000001", "globalEventType": "EmailHardBounce" }
          ]
        },
        {
          "stepName": "b1111111-1111-4111-8111-000000000002",
          "stepTitle": "Intro Email",
          "type": "SendAnEmail",
          "parentStepName": "RootNode",
          "stepAttributes": { "scheduledDaysUntilStart": 0, "scheduledStartTimeInMinutes": 600 }
        },
        {
          "stepName": "b2222222-2222-4222-8222-000000000003",
          "stepTitle": "Intro Call",
          "type": "MakeACall",
          "parentStepName": "b1111111-1111-4111-8111-000000000002",
          "stepAttributes": { "scheduledDaysUntilStart": 2, "scheduledStartTimeInMinutes": 600 }
        }
      ]
    },
    {
      "isMainCadence": false,
      "subCadenceName": "Positive",
      "steps": [
        {
          "stepName": "Positive",
          "stepTitle": "Positive",
          "type": "SubRoot",
          "rules": [
            {
              "ruleName": "c3333333-3333-4333-8333-000000000004",
              "ruleConditions": [
                { "ruleConditionName": "d4444444-4444-4444-8444-000000000005", "value": "EmailReply" },
                { "ruleConditionName": "d4444444-4444-4444-8444-000000000006", "value": "CallMeaningfulConnect" }
              ]
            }
          ]
        },
        {
          "stepName": "e5555555-5555-4555-8555-000000000007",
          "stepTitle": "Book the meeting",
          "type": "SendAnEmail",
          "parentStepName": "Positive",
          "stepAttributes": { "scheduledDaysUntilStart": 0, "scheduledStartTimeInMinutes": 600 }
        }
      ]
    },
    {
      "isMainCadence": false,
      "subCadenceName": "Negative",
      "steps": [
        {
          "stepName": "Negative",
          "stepTitle": "Negative",
          "type": "SubRoot",
          "rules": [
            {
              "ruleName": "c3333333-3333-4333-8333-000000000008",
              "ruleConditions": [
                { "ruleConditionName": "d4444444-4444-4444-8444-000000000009", "value": "CallNotInterested" }
              ]
            }
          ]
        },
        {
          "stepName": "e5555555-5555-4555-8555-000000000010",
          "stepTitle": "Check back next quarter",
          "type": "MakeACall",
          "parentStepName": "Negative",
          "stepAttributes": { "scheduledDaysUntilStart": 90, "scheduledStartTimeInMinutes": 600 }
        }
      ]
    }
  ]
}
```

On an **update**, carry every track forward. A track omitted from `cadences` is deleted along with its steps, and a SubRoot sent without its `rules` loses its entry criteria. Retained SubRoot and track steps keep their `id`s, like any other step.
