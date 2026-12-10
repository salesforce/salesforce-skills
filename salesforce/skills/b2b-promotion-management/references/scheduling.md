# Default promotion schedule

Every new draft gets 45 calendar days unless the merchant gives another duration or
explicit dates. A merchant edit wins; show the revised draft for approval. The
default duration does not authorize creation or activation.

The timezone is the merchant's Salesforce user timezone (`User.TimeZoneSidKey`, see
the [lookups](workflow.md#lookups)); do not ask for it. The default start is 12:00 AM
tomorrow in that timezone; the end is 12:00 AM on the start date plus 45 calendar
days, at the same local clock time. Across daylight-saving changes, 45 calendar days
can differ from 45 × 24 hours; keep the local clock time. For example, with today
10/10/2026 in America/Los_Angeles:

```
10/11/2026 12:00 AM to 11/25/2026 12:00 AM PT (45 days)
```

Show dates in the user's locale (`User.LocaleSidKey`, `en_US` → `en-US`) with the
zone name from `Intl.DateTimeFormat(locale, {timeZoneName: 'shortGeneric'})`: `PT`,
`ET`, or a name such as `India Time`. Month and day are not zero-padded in `en-US`:
`12/1/2026`, not `12/01/2026`. A merchant-chosen duration replaces the `(45 days)`
count with its own. A merchant-chosen local time that repeats on a
daylight-saving change uses the first occurrence; one that does not exist moves to
the next valid time, shown in the draft. A merchant-chosen start that has already
passed moves to the next 12:00 AM, shown in the draft.

Template, copy and AI seeds use the default schedule unless the merchant chose other
dates. Coupon dates equal the promotion dates.

Send `startDateTime` and `endDateTime` as UTC under the
[serialization rules](creation-contract.md); 12:00 AM PDT on 10/11/2026 is
`2026-10-11T07:00:00Z`. Verify both instants on readback. If approval comes after the
proposed start has passed, move the start to the next 12:00 AM, keep the duration,
and show the revised draft for fresh approval.
