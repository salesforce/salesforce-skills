# Create a new email template or call script

Used from Step 3 of the cadence skill when the library scan finds no match for a step.

**Creating a template is a write** - it goes through the same propose → confirm gate as the cadence. Show the subject/body (email) or script text (call) for approval before the POST (with the widget, the step's detail panel shows it). Put a new email template in the folder chosen under "Template folders" below (default: Email Templates from Salesforce).

**`EmailTemplate`** (email steps):

```
dispatch(method: "POST", url: "/services/data/<apiVersion>/sobjects/EmailTemplate",
         body: { "Name": "BMW New Model - Reveal Announcement", "DeveloperName": "BMW_New_Model_Reveal",
                 "TemplateType": "custom", "UiType": "SFX",
                 "Subject": "Meet the all-new {{{Sender.CompanyName}}} lineup",
                 "HtmlValue": "<p>Hi {{{Recipient.FirstName}}}, ...</p>",
                 "FolderId": "[chosen template folder Id]", "IsActive": true })
```

- **Always create a Lightning template - `UiType: "SFX"` with `TemplateType: "custom"` and the body in `HtmlValue`** (as above). Cadence email steps only accept Lightning (`SFX`) templates; a classic Aloha/`text` template is rejected on the write (see the Match rule in Step 3). Don't create Aloha templates for cadence steps.
- Merge fields use **triple braces**: `{{{Recipient.FirstName}}}`, `{{{Sender.FullName}}}`, `{{{Sender.CompanyName}}}`, `{{{Sender.PhoneNumber}}}`, `{{{Sender.Signature}}}`.
- For an **`AutoSendAnEmail`** step the template MUST be `IsActive: true` and live in a **shared template folder**, never a personal `005…` folder - otherwise the auto-send step is silently downgraded and the `templateId` is rejected (see the `AutoSendAnEmail` template placement rule in Step 3). For a manual `SendAnEmail` step a personal-folder template is fine.

**`CallTemplate`** (call scripts, KeyPrefix `0Wu`, labeled "Call Script"):

```
dispatch(method: "POST", url: "/services/data/<apiVersion>/sobjects/CallTemplate",
         body: { "Name": "BMW New Model - Intro Call", "Description": "Opening call script for the new-model announcement cadence",
                 "TemplateType": "Text", "HtmlBody": "Hi {{{Recipient.FirstName}}}, this is ... calling from ..." })
```

- Writable fields are `Name`, `Description`, `TemplateType` (picklist: `Text` or `Flow` - use `Text` for a written script), and `HtmlBody` (the script text, up to 32,000 chars). A `CallTemplate` has **no folder and no `IsActive` field** - it is not placed in a template folder the way an `EmailTemplate` is.
- Reference it from a `MakeACall` step exactly like an email template: put its Id in the step's `stepAttributes.templateId`.

The POST response returns the new record's `id` - use that value as the `templateId` on the corresponding step when you compose the cadence body.

## Keep numbered series in order

Used from Step 3 ("Attaching templates", step 5) of the cadence skill and from updates (`update.md`).

- **New templates are named by purpose, not number** ("Value nudge", "Case study share", "Breakup note"), with no sequence number in the Name or Subject, so they never fall out of order.
- **Order words.** A template's Name carries an order word when it has an ordinal (First, Second, Third … Tenth; 1st, 2nd, 3rd), a number ("Follow-up 2", "Email 3", "#2"), or a day marker ("Day 30/60/90"). End words (Final, Last, Break-up) mark the end of a series and always stay on its last step.
- **Family.** Templates whose Names match apart from the order word (and words like Touch / Follow Up) are one family, e.g. "Reengage Prospects - First Touch / Second Follow Up / Third Follow Up". "Second Follow Up, New Prospects" is a different family. Use judgment, not exact matching.
- **New cadences reusing a family:** assign its templates in order along the track (First on the earliest email, then Second, and so on; an end-word template last), not by recent use.
- **Edits.** Whenever an email step is inserted, moved, or removed (in an update, or when revising a proposal), compare each family's order with the new step order. Giving a new step the next unused number ("Third Follow Up" for a step placed between First Touch and Second Follow Up) counts as out of order.
  - **Clear series** (two or more templates from one family on the track, and the order breaks): ask before showing the plan, with `AskUserQuestion`. In the question, show the order in one line, e.g. "Now: First Touch → *new* → Second → Third → Fifth. Shifted: First → Second → Third → Fourth → Fifth." Options:
    - **Shift templates so the series stays in order (Recommended)**: reassign the family by position, so the earliest series step gets the lowest order word and so on. Take each needed template from the same family in the library (active, Lightning; the auto-send filter still applies). If the family has no template for a position (e.g. no "Sixth"), use a new purpose-named template for it and say so in the templates bullet. An end-word template stays on the last step.
    - **Keep the templates as they are**
    - **Use a new purpose-named template for the new step**
  - **Possible series** (only one template with an order word on the track, or mixed families): don't ask. Add one clause to the templates bullet, e.g. "Step 3 uses 'Third Follow Up, New Prospects'; say 'renumber' if the order looks off."
- **Show it:** in the before → after, list every step whose template changes ("Step 4: Second Follow Up → Third Follow Up"). In an update, each such step's `stepAttributes.templateId` goes in `approved.json`; retained steps keep their `id`.

## Template folders

Used from the main skill's Step 3 whenever a cadence needs new email templates or a copied auto-send template.

**Wording.** Call any email template folder that isn't personal a **shared template folder**. Never call a template folder "public" or say one "isn't public": Lightning template folders get access only through sharing with users, roles, or groups, and `AccessType = 'Hidden'` in the API is normal for them. The only truly private template folder is **My Private Email Templates**, whose folder Id is the user's Id (`005…`); it can't be shared. (Cadence folders have their own private/public setting; see `folderId` above.)

**Choose a template folder** whenever the cadence has new email templates or a copied auto-send template (call scripts have no folder). Pick in this order:
1. **The folder the user names**, for this cadence.
2. **The `[CUSTOMIZE]` default template folder** (out of the box: **Email Templates from Salesforce**). Look it up by name: `SELECT Id, Name, DeveloperName FROM Folder WHERE Type = 'EmailTemplate' AND Name = '[folder name]' LIMIT 1`.
3. **Not found?** Use a folder already used by existing cadence steps, which shows it works for cadences: `SELECT TemplateId FROM ActionCadenceStep WHERE Type IN ('SendAnEmail','AutoSendAnEmail') AND TemplateId != null LIMIT 200`, then `SELECT FolderId, FolderName FROM EmailTemplate WHERE Id IN (...) AND IsActive = true AND UiType = 'SFX'`. Keep folders whose Id doesn't start with `005`.
4. **Still none?** Any other email template folder that isn't personal: `SELECT Id, Name, DeveloperName, AccessType FROM Folder WHERE Type = 'EmailTemplate' ORDER BY Name LIMIT 50` (no `AccessType` filter). Prefer one named like "Cadence Templates".
5. **None found:** ask with `AskUserQuestion`: **I'll create and share one in Salesforce and tell you its name** · **Put new templates in My Private Email Templates** (offer this only when the cadence has no auto-send steps; fine if only you work this cadence).

Name the folder in the templates bullet (main skill, Step 4). When the user picks or names a different folder, offer once to save it as the default (see the main skill's "Remembering preferences").

**Access.** The skill has no way to check folder sharing. Never say that the people working the cadence have access; state what's required. When new templates are involved, put the sharing reminder in the templates bullet (main skill, Step 4), not a separate line.
