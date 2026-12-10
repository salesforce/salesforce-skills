# Pick a reference cadence (generic or purpose-only requests)

Used from Step 2 of the cadence skill when the rep names a purpose but not the steps.

**Generic / purpose-only requests - find a reference cadence first.** When the ask names a purpose but not the steps (e.g. "I'm a sales manager, create a cadence for onboarding new customers", "build me a renewal cadence"), search the org for cadences related to that purpose and use the closest proven match as a structural template - mirror its step types, ordering, timing, and branching rather than inventing a shape.

**Start from the Step 2 scan - don't re-query.** The duplicate check's Pass 1 (Step 2 of the skill) already returned every candidate's `Name`, `Description`, `State`, usage counts, and main-track step counts by type, plus the name-keyword matches. Use those rows here.

**Only proven cadences can be a reference.** Leave out any cadence whose `TotalTargets` is 0 or blank: it has never been run, so its shape is unproven. (Salesforce updates `TotalTargets` once a day, so a cadence launched today also reads 0 and is left out.) This filter applies only to choosing a reference, never to the duplicate check.

Pick the reference from what's left by weighing **two axes equally - relevance and proven performance:**

- **Relevance** - how closely the cadence's purpose matches the request (its `Name` and `Description`, right segment and motion).
- **Proven performance** - how much the cadence has actually been used *and how well prospects engaged with it*. Read this from two sources, coarse then granular:
  - **Usage counts on `ActionCadence`** (lifetime, whole-cadence, updated once a day):
    - **`SuccessfulCompletions`** - total successful dispositions (e.g. success, customer engaged, customer connected) on completion. The strongest proof the shape works.
    - **`TotalTargets`** - total targets ever assigned. High targets with few completions means popular-but-unproven; use as a secondary signal.
    - **`ActiveTargets`** - targets currently running. Signals it's still in live use, not abandoned.
  - **Recent engagement metrics on `ActionCdncStpMonthlyMetric`** (per-step, monthly) - the finest read on whether a cadence's messaging and steps actually *land*, not just finish. This entity stores monthly engagement counts per `ActionCadenceStep`; the step's `ActionCadenceId` (via the `ActionCadenceStep` master-detail) rolls them up to the cadence. Use these engagement fields as the reference signal:
    - **`AllEmailsOpenedCount`**, **`AllEmailsRepliedCount`**, **`AllEmailsLinkClickedCount`** - email engagement (opens, replies, tracked-link clicks).
    - **`AllCallsMeaningfulConnect`** - calls that reached a real conversation.

    Query only the **last 6 months** (`CreatedDate >= LAST_N_MONTHS:6`), only for the proven candidates, and sum each field per cadence:

    ```
    dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
             queryParams: { "q": "SELECT ActionCadenceStep.ActionCadenceId, SUM(AllEmailsOpenedCount) opened, SUM(AllEmailsRepliedCount) replied, SUM(AllEmailsLinkClickedCount) clicked, SUM(AllCallsMeaningfulConnect) connects FROM ActionCdncStpMonthlyMetric WHERE CreatedDate >= LAST_N_MONTHS:6 AND ActionCadenceStep.ActionCadenceId IN ('[Id 1]', '[Id 2]', …) GROUP BY ActionCadenceStep.ActionCadenceId ORDER BY SUM(AllEmailsRepliedCount) DESC" })
    ```

    A cadence with strong replies and meaningful connects (relative to its send volume) is proven to *engage*, not just to complete - prefer its shape, timing, and step mix as the template. Read the two sources together: completion counts prove the cadence finishes; engagement metrics prove prospects actually responded along the way. The entity requires Engagement Alerts to be enabled, so the query may return no rows; then rely on the usage counts.

Neither axis dominates: a strong purpose match with light usage and a heavily-engaged cadence with a looser purpose match are both viable references - judge them together rather than filtering on one first. When they conflict, weigh them evenly. Use `ActiveTargets` and recent engagement (replies, meaningful connects) to break near-ties toward what's live and landing today. Don't copy a popular-but-off-purpose cadence just because it has usage when nothing relevant exists - treat it as a loose shape hint at most.

**Read the steps of the top 1-2 candidates only** (the Step 2 "Pass 2" query, with their Ids) to see how each is built. Base the draft on the best overall and, in the Step 4 proposal, say which cadence you used and why (e.g. "closest purpose match, most-completed for this use case, and the strongest reply/connect rates over the last 6 months"). The "Modeled on" bullet goes first in "Defaults I used".

**When no proven cadence fits.** If no cadence with `TotalTargets` above 0 is on-purpose (common in orgs that haven't run many cadences), don't model on an unproven one. Fall back to the org's general conventions (Step 1 config, the most recent cadences' timing and channel mix) and say in the proposal that no proven reference was found. If the request gave no step count, ask only the step-count question from Step 1 of the skill (default 6 steps, email and call mix) before drafting.


