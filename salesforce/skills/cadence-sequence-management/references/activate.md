# Activate a cadence (Step 7)

A newly created cadence lands in **`Draft`** - reps can't enroll targets until it's **`Active`**. Activate it through the cadence Connect API: PUT the cadence with a body that holds **only** `state`:

```
dispatch(method: "PUT", url: "/services/data/<apiVersion>/connect/sales/cadences/[cadenceId]",
         body: { "state": "Active" })
```

This is not the Step 5 full-replacement update: a state-only body saves just the cadence's state and leaves its name, description, folder, steps, and rules as they are. `Active` is the only accepted value. It works on version 2 cadences in `Draft`.

- **Send `state` alone.** A body that also carries `name`, `description`, `folderId`, `cadences`, `cadenceVersion`, or `flowDefinitionId` is rejected (`CadenceV2StateWithOtherChanges`). To save edits and activate, PUT the edits first (Step 5), then send the activation as a second PUT.
- **Never send `state` when creating.** A new cadence is always created as `Draft`, and a create body with `state` is rejected (`CadenceV2StateNotAllowedOnCreate`). To create and activate, create it first (Step 5), then PUT the activation.
- **Never PATCH `State` on `sobjects/ActionCadence`.** That path is refused with `INSUFFICIENT_ACCESS` "Field 'State' is read-only in the Lightning UI (layout or Dynamic Forms) and cannot be set." Don't fall back to it, and don't tell the rep a page-layout change fixes it.
- **Response.** The PUT returns the upsert response: `isSuccess`, `cadenceId`, and, on failure, the error under `cadenceErrors` (keyed `Main`). Activating a cadence that is already `Active` succeeds and changes nothing.
- **Rejections to translate:**
  - `CadenceV2StateNotEnabled`, or a 400 saying `state` isn't a known field - this org can't activate cadences through the API yet. Tell the rep to activate it in Cadence Builder; the cadence is saved and still `Draft`.
  - `CadenceV2NotWritableCadence` - the cadence is `Inactive` (paused). This API can't reactivate it: tell the rep to resume it in Cadence Builder.
  - `CadenceV2StateManagedByFlow` - a version 3 cadence, whose state follows its Flow. Tell the rep to activate the Flow instead.
  - A failure under `Main` naming a step, track, or rule - the cadence's own content didn't pass activation (see "Activation re-checks branches" below). Nothing was saved, and the cadence is still `Draft`.

- **Only activate when the user explicitly asks** ("activate it", "make it live", "ready to activate"), or accepts the Step 7 activate-and-enroll offer. Creating/updating a cadence does NOT imply activation - leave it in `Draft` otherwise so nothing enrolls before the user is ready.
- Activation is a write to a live outreach mechanism - keep it behind the same confirmation gate. Confirm the cadence is the one they mean, then PUT.
- **Pause or resume** isn't available through this API: an active cadence can only be paused in Cadence Builder, and an `Inactive` one resumed there. Say so instead of attempting a write. An active cadence can't go back to `Draft` at all.
- **Verify** with a re-query and report the new state:

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT Id, Name, State, toLabel(State) StateLabel FROM ActionCadence WHERE Id = '[cadenceId]'" })
```

```
✅ Activated: [Cadence Name] - State is now [StateLabel, e.g. Active]. Targets can be enrolled.
```

If the state didn't change to `Active`, say what it actually returned - don't claim activation on an unconfirmed write.

**Activation re-checks branches.** Some branch setups save fine but fail when activated: a track entered on a bounce, out-of-office, or other value not in the allowed entry events table (`branches-and-rules.md`); an event duplicated across tracks or with a Root exit rule; or an event whose channel has no matching step outside the track. Report the server's message, name the track, and propose the fix (e.g. move the bounce to a Root exit rule).
