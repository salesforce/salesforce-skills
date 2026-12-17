# Campaign pulse: steps 3, 4 and 6–9

Read this file for every mode except Overview and the named-Campaign status check. It holds the deliverability, messaging, audiences, Marketing Intelligence, freshness and pacing steps; the rules, the canonical flow, steps 0–2, 5 and 10–12, the "Data 360 SQL" section and the widget template in SKILL.md still apply, and step numbers match across both files.

Setup checks 2–4 (check 1 is in SKILL.md step 1), applied after the read wave like check 1:

| # | Check | If missing |
|---|---|---|
| 2 | The segment and activation reads answer (step 6) | Skip segments and activations; say "segments and activations not reachable" |
| 3 | A data space has usable Marketing Intelligence models (step 7) | Skip MI and pacing; say "no paid media sources connected". If a `/modeling` read failed, list MI and pacing under Not checked instead (step 7) |
| 4 | A paced media buy has a budget: `Media_Buy_Budget` (step 9) | Show spend to date only; say "no budget set, pacing not computed" |

**Deliverability line (step 12 card):** `deliverability` appears **only on the Deliverability card and the Everything card**: the sends summary from the text output when steps 3–4 ran, or on Everything mode when they were skipped, "Deliverability: not checked". Other section cards (Audiences & data, Pacing) **omit it entirely**; never show "not checked (not asked)" for it on a card that isn't about it.

Fields these steps query without a describe:

| Object | Signal | Fields used |
|---|---|---|
| `MessagingDeliveryError` | SMS / WhatsApp / messaging delivery failures and blocks | `CreatedDate`, `FailureReason`, `FlowEntity`, `MessagingChannelId` |
| `MessagingChannel` | Channel type for messaging failures and opt-outs | `MasterLabel`, `MessageType` (picklist: `Sms`, `WhatsApp`, `Rcs`, …), `IsActive` |
| `CommSubscriptionConsent` | Messaging opt-outs (STOP replies), dated | `PrivacyConsentStatus` (picklist), `ConsentCapturedDateTime`, `CommSubscriptionChannelTypeId` |
| `MessagingEndUser` | Opted-in messaging audience (opt-out-rate base) | `MessagingConsentStatus`, `IsFullyOptedIn`, `MessagingChannelId` |
| `DataStream` | Data stream run status | `Name`, `DataStreamStatus`, `ImportRunStatus`, `LastRefreshDate`, `LastDataChangeStatusErrorCode` |

# 3. Email delivery health

Count delivery per send from engagement events (`ssot__BulkEmailMessageId__c` holds the `ListEmail` Id); do not query undocumented `ListEmail` totals. Send these reads as "Data 360 SQL" in SKILL.md says, in the data space it resolves.

Once the data space is resolved, read the window and the 28-day baseline in one query, which also applies the rate rules below, so the card copies its values instead of computing them. One row per window send, largest first, each carrying the org baseline:

```
dispatch(method: "POST", url: "/services/data/<apiVersion>/ssot/mcp/execute",
         body: { "toolName": "d360_query_sql", "paramsJson": "{\"dataspace\":\"<dataSpace>\",\"input\":{\"sql\":\"WITH w AS (SELECT ssot__BulkEmailMessageId__c AS sendId, SUM(CASE WHEN ssot__EngagementChannelActionId__c = 'SEND_STATUS' AND ssot__EmailRecipientSendStatus__c = 'SENT' THEN 1 ELSE 0 END) AS sends, SUM(CASE WHEN ssot__EngagementChannelActionId__c = 'BOUNCE' AND (ssot__IsFalseBounce__c IS NULL OR ssot__IsFalseBounce__c <> true) THEN 1 ELSE 0 END) AS bounces, SUM(CASE WHEN ssot__EngagementChannelActionId__c = 'COMPLAINT' THEN 1 ELSE 0 END) AS complaints, SUM(CASE WHEN ssot__EngagementChannelActionId__c = 'UNSUBSCRIBE' THEN 1 ELSE 0 END) AS unsubscribes FROM ssot__EmailEngagement__dlm WHERE ssot__EngagementChannelTypeId__c = 'EMAIL' AND ssot__EngagementChannelActionId__c IN ('SEND_STATUS','BOUNCE','COMPLAINT','UNSUBSCRIBE') AND ssot__EngagementDateTm__c >= '<windowStart>' GROUP BY ssot__BulkEmailMessageId__c), p AS (SELECT ssot__BulkEmailMessageId__c, SUM(CASE WHEN ssot__EngagementChannelActionId__c = 'SEND_STATUS' AND ssot__EmailRecipientSendStatus__c = 'SENT' THEN 1 ELSE 0 END) AS sends, SUM(CASE WHEN ssot__EngagementChannelActionId__c = 'BOUNCE' AND (ssot__IsFalseBounce__c IS NULL OR ssot__IsFalseBounce__c <> true) THEN 1 ELSE 0 END) AS bounces, SUM(CASE WHEN ssot__EngagementChannelActionId__c = 'UNSUBSCRIBE' THEN 1 ELSE 0 END) AS unsubscribes FROM ssot__EmailEngagement__dlm WHERE ssot__EngagementChannelTypeId__c = 'EMAIL' AND ssot__EngagementChannelActionId__c IN ('SEND_STATUS','BOUNCE','UNSUBSCRIBE') AND ssot__EngagementDateTm__c >= '<baselineStart>' AND ssot__EngagementDateTm__c < '<windowStart>' GROUP BY ssot__BulkEmailMessageId__c), b AS (SELECT COUNT(*) AS baselineSendIds, 100.0 * SUM(bounces) / NULLIF(SUM(sends), 0) AS baselineBouncePct, 100.0 * SUM(unsubscribes) / NULLIF(SUM(sends), 0) AS baselineUnsubPct FROM p WHERE sends >= 100), g AS (SELECT w.*, CASE WHEN w.sends >= 100 AND 100.0 * w.bounces / w.sends > 2 * b.baselineBouncePct THEN 'bounce ' ELSE '' END || CASE WHEN w.sends >= 100 AND 100.0 * w.complaints / w.sends > 0.1 THEN 'complaint ' ELSE '' END || CASE WHEN w.sends >= 100 AND 100.0 * w.unsubscribes / w.sends > 2 * b.baselineUnsubPct THEN 'unsubscribe' ELSE '' END AS overRate FROM w CROSS JOIN b) SELECT g.sendId, g.sends, g.bounces, g.complaints, g.unsubscribes, ROUND(100.0 * g.bounces / NULLIF(g.sends, 0), 2) AS bouncePct, ROUND(100.0 * g.complaints / NULLIF(g.sends, 0), 3) AS complaintPct, ROUND(100.0 * g.unsubscribes / NULLIF(g.sends, 0), 2) AS unsubPct, CASE WHEN g.sendId IS NULL THEN NULL WHEN g.sends = 0 THEN 'TOO_FEW' WHEN g.sends < 100 AND (g.bounces >= 10 OR g.complaints >= 1) THEN 'BROKEN' WHEN g.sends < 100 THEN 'TOO_FEW' WHEN g.overRate <> '' THEN 'FLAG' ELSE 'OK' END AS verdict, TRIM(g.overRate) AS overRate, b.baselineSendIds, ROUND(b.baselineBouncePct, 2) AS baselineBouncePct, ROUND(b.baselineUnsubPct, 2) AS baselineUnsubPct FROM b LEFT JOIN g ON 1 = 1 ORDER BY g.sends DESC\",\"rowLimit\":500}}" })
```

If the user named a past window, add `AND ssot__EngagementDateTm__c < '<windowEnd>'` to the `w` read. If it returns 500 rows it was cut off: grade the sends it returned and list "Email sends: only the 500 largest graded" under **Not checked**, so the cut-off is never silent. With no window sends it returns one row whose `sendId` is null, carrying only the baseline.

The rules the query applies, so the card can explain them: the 28-day baseline is one aggregate rate over every `ListEmail` Id with at least 100 sends in the baseline, so small sends can't skew it; with `baselineSendIds` 0 it is "n/a" and no send is flagged on bounce or unsubscribe rate. Bounce rate = bounces / sends; complaint rate = complaints / sends; unsubscribe rate = unsubscribes / sends. A send is flagged when its bounce rate or its unsubscribe rate is over 2 × that rate's baseline, or its complaint rate is over 0.1 % (skill defaults). A send with fewer than 100 sends is too small to judge by rate, so don't flag it on rates, but never drop it silently: flag it **Broken** when it has 10 or more bounces or 1 or more complaints (skill defaults), and otherwise list it as "too few sends to judge" with its send, bounce and complaint counts (see step 12). Unsubscribes alone never flag a small send.

Read each row's `verdict` as given: `FLAG` is an issue on the rates in `overRate` (show that rate against its baseline, or against 0.1 % for complaints), `BROKEN` is a **Broken** small send, `TOO_FEW` goes in "too few sends to judge" (with 0 sends it went out before the window and only its later events fall inside: write "sent before the window" in place of "0 sent"), and `OK` is healthy. Don't recompute rates or thresholds; the percentages are already rounded for the card. **Every rate finding shows the count it rests on**, so a rate on a small send never reads as a big problem: "bounce 6.8% (82 of 1,206 sent) vs 1.4% org baseline", "complaints 0.4% (2 of 500 sent), over 0.1%"; a `BROKEN` small send gives its counts ("12 bounces of 60 sent"). With no sends in the window, the deliverability line reads "0 sends in window" and its rates are "n/a". Spam-trap hits and throttling aren't available; when this step runs, list them under **Not checked**. Report counts and the derived rates; never list recipients.

Name each send from the step-2 inventory. The inventory only holds sends edited in the window, and flow sends are rarely edited after setup, so when the aggregate has `ListEmail` Ids that aren't in it, look up their names and campaign links once the aggregate returns, at most 100 Ids per query, sent in parallel (skip it when every Id is already in the inventory). A flagged send names its flow (`FlowRecordElement.FlowRecordVersion.FlowRecord`, step 2) in its Item, as one send finding, not a flow row:

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT Id, Name, CampaignId, FlowRecordElement.FlowRecordVersion.FlowRecord.AssociatedRecordId FROM ListEmail WHERE Id IN ('<id1>','<id2>', …)" })
```

Then grade only the sends on a live campaign (see "Scope" in step 2): the rate flags, "too few sends to judge" and the deliverability line's totals all count those sends alone, and the rest go into the "Outside live campaigns" count. An Id that matches no `ListEmail` record (for example engagement loaded from a file) has no campaign, so it is outside live campaigns too. The baseline stays org-wide on purpose: it is the org's normal rate to compare against, and live campaigns rarely have 28 days of history; say "org baseline" beside it.

An empty `ListEmail` inventory does not prove there were no sends: flow sends can leave a stale Draft ListEmail row. Still run the engagement aggregate. Only report "0 sends in window; bounce, complaint and unsubscribe rates n/a" when the sum of `sends` is 0 (no SEND_STATUS rows); compute no rates then. When it has sends but none on a live campaign, report "0 sends on live campaigns in window" with rates n/a in the deliverability line. Either way it is not a **Not checked** item, since the reads succeeded.

# 4. Messaging delivery health

Covers SMS, WhatsApp and RCS, not email (step 3). Messaging failures and opt-outs carry no campaign link (`FlowEntity` is free text, and consent is per channel), so this step is channel-wide, not scoped to live campaigns: say "channel-wide" on each messaging finding and in the deliverability line. First map each messaging channel to its type, so failures and opt-outs split by channel:

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT Id, MasterLabel, MessageType, IsActive FROM MessagingChannel LIMIT 200" })
```

`MessageType` is the channel type (standard values such as `Sms`, `WhatsApp`, `Rcs`). Build a channelId → type map. If it returns no channels, the org has no messaging to check: send none of this step's other reads, show "messaging: no channels" in the deliverability line, and add no messaging row or **Not checked** item. So send this read in the first wave and the rest of step 4 once it returns, in the same turn as step 3's SQL (which waits for the data-space list), or with step 3's name lookup when the SQL went in the first wave. Messaging send totals aren't available, so messaging health is read from failures, opt-outs and the opted-in audience, never from a send total.

**Delivery failures — this window versus a trailing four-week baseline.** Read the window count per channel and flow, the latest window rows for evidence, and the baseline count per channel:

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT COUNT(Id) n, MessagingChannelId, FlowEntity FROM MessagingDeliveryError WHERE CreatedDate >= <windowStart> GROUP BY MessagingChannelId, FlowEntity LIMIT 200" })
```

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT CreatedDate, FailureReason, FlowEntity, MessagingChannelId FROM MessagingDeliveryError WHERE CreatedDate >= <windowStart> ORDER BY CreatedDate DESC LIMIT 200" })
```

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT COUNT(Id) n, MessagingChannelId FROM MessagingDeliveryError WHERE CreatedDate >= <baselineStart> AND CreatedDate < <windowStart> GROUP BY MessagingChannelId LIMIT 200" })
```

If the user named a past window, add `AND CreatedDate < <windowEnd>` to the two window reads above (not the baseline read, which already ends at `<windowStart>`). Window errors per channel are the sum of the first query's counts for that channel; if that grouped read returns 200 rows it is cut off (see Rules). `FailureReason` can't be grouped or filtered in SOQL, so take the evidence (the most common reasons per channel) from the latest rows; if that read returns 200 rows, it is the latest 200 only, so say "latest 200 failures" on the evidence. Per channel compare the **failure rate as errors per day**: window errors ÷ window length in days, against baseline errors ÷ 28. Flag a channel **Broken** when its window failure-per-day rate is over **2×** its trailing four-week rate (skill default); with no baseline errors, flag only when the window holds 10 or more (skill default) and say the baseline was empty. This is a failure-volume rate over time, not a rate over sends — say so on the finding, with both counts ("42 failures in 1 day vs 28 in the prior 4 weeks").

**Opt-outs (STOP replies) and WhatsApp blocks — against the opted-in audience on each channel.** Read opt-out events dated in the window:

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT COUNT(Id) n, CommSubscriptionChannelType.MessagingChannelId chan FROM CommSubscriptionConsent WHERE PrivacyConsentStatus = 'OptOut' AND ConsentCapturedDateTime >= <windowStart> GROUP BY CommSubscriptionChannelType.MessagingChannelId LIMIT 200" })
```

For a named past window, add `AND ConsentCapturedDateTime < <windowEnd>`. Only when a channel has opt-outs or WhatsApp blocks, read its opted-in audience as the denominator, in the same turn as step 3's name lookup; with none, skip it:

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT COUNT(Id) n, MessagingChannelId FROM MessagingEndUser WHERE IsFullyOptedIn = true AND MessagingChannelId IN ('<channelId1>','<channelId2>', …) GROUP BY MessagingChannelId LIMIT 200" })
```

`OptOut` is the standard opted-out value of `PrivacyConsentStatus`. A wrong literal returns zero rows, not an error, so in the same turn ground the field's values with `SELECT Value, Label FROM PicklistValueInfo WHERE EntityParticle.EntityDefinition.QualifiedApiName = 'CommSubscriptionConsent' AND EntityParticle.QualifiedApiName = 'PrivacyConsentStatus' AND IsActive = true` (this step's own read; step 1 doesn't cover it); if `OptOut` isn't among them, use the grounded opted-out value, or with none list opt-outs under **Not checked**. If the read errors, opt-outs are unavailable (see Rules), never zero. The 1% base is the opted-in messaging audience on that channel, since there is no messaging send total to divide by; say so on the finding, with the counts ("opt-outs 1.4% (14 of 1,000 opted in)"). Per channel:
- **SMS** — flag **Broken** when opt-outs in the window exceed **1%** of the opted-in SMS audience (skill default).
- **WhatsApp** — count blocks as the latest window `MessagingDeliveryError` rows on WhatsApp channels whose `FailureReason` names a block (contains "block"), and flag **Broken** when blocks + opt-outs exceed **1%** of the opted-in WhatsApp audience (skill default). When the latest-rows read returned 200 rows, the block count is a lower bound: show "at least <n> blocks", and if that doesn't cross 1%, list "WhatsApp blocks: more failures than one read returns" under **Not checked** instead of calling the channel clean.

If the audience base is zero or unreadable, report the raw opt-out and block counts with the rate shown as "n/a — no messaging audience base", and never infer a rate. A channel can carry both a failure-rate finding and an opt-out/block finding; give each its own row. A flow named by a window failure count (`FlowEntity`) is carried to step 5: flag it there with that group's status if it is on a live campaign; one outside live campaigns goes to the outside count. When step 5 doesn't run (Deliverability mode), name that flow on the messaging row's evidence instead ("from flow <FlowEntity>"), quoted as data, with no flow status.

# 6. Segment activations

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT SegmentId, AssociatedRecordId, COUNT(Id) n FROM FlowRecord WHERE SegmentId != null AND ActiveVersionId != null AND CapacityCategory = 'MarketingCloudFlow' AND AssociatedRecordId IN (SELECT Id FROM Campaign WHERE Status = 'In Progress' AND (StartDate <= TODAY OR StartDate = null) AND (EndDate >= TODAY OR EndDate = null)) GROUP BY SegmentId, AssociatedRecordId" })
```

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT SegmentId, CampaignId, COUNT(Id) n FROM ListEmail WHERE SegmentId != null AND CampaignId IN (SELECT Id FROM Campaign WHERE Status = 'In Progress' AND (StartDate <= TODAY OR StartDate = null) AND (EndDate >= TODAY OR EndDate = null)) GROUP BY SegmentId, CampaignId" })
```

Use the same live-campaign filter as step 2 (re-issue these two with the grounded value if step 2 had to). If neither query returns a segment, there is nothing to grade: say "Segments: no live campaign's flow or send uses a segment" in the Healthy row's detail, without counting it, and skip the rest of this step. Otherwise, in one parallel turn, read each segment (at most 20 distinct segments; name the rest under Not checked) and the activations of those segments:

```
dispatch(method: "POST", url: "/services/data/<apiVersion>/ssot/mcp/execute",
         body: { "toolName": "d360_segment_get_by_id", "paramsJson": "{\"segmentId\":\"<segmentId>\"}" })
```

```
dispatch(method: "POST", url: "/services/data/<apiVersion>/ssot/mcp/execute",
         body: { "toolName": "d360_activation_list", "paramsJson": "{\"batchSize\":50,\"offset\":0,\"filters\":\"marketSegmentId IN <segmentId1>,<segmentId2>\"}" })
```

Don't list segments with `/ssot/segments`: every segment carries its full filter definition, so a page of an org's segments runs past what the host can read, and most of them belong to no live campaign. Each read returns the segment as `result.segments[0]`. Read its `displayName`, `segmentStatus`, `publishStatus`, `publishInterval`, `lastPublishedEndDateTime` and `lastSegmentMemberCount`, and ignore `includeCriteria` and `includeDbt`. The activations come back as `result.activations`, already limited to these segments (the filter's Ids are unquoted and comma-separated). If a page returns 50 rows, read the next with `offset` 50, and stop after 4 pages; name any activations past 200 under Not checked. For each, read `segmentId`, `name`, `status`, `refreshType`, `lastPublishDate`, `lastPublishStatus`.

Flag as **Broken** a segment or activation whose status isn't `ACTIVE`, or a publish whose status is a failure. Flag as **Stale** a segment with `lastSegmentMemberCount = 0`, or a segment whose `publishInterval` is a schedule (not `NO_REFRESH`) with `lastPublishedEndDateTime` older than one interval; an activation follows its segment's interval. A `NO_REFRESH` segment has no interval to miss, and a null `publishStatus` on one is not a finding. Template activations (`activationType = 'TEMPLATE'`, `lastPublishStatus = 'NOTSUPPORTED'`) are not findings. Each segment row names the live campaign(s) that use it: resolve each row's `AssociatedRecordId` / `CampaignId` to a name from the step-2 inventory (first three, then "+n more"). Its data as of is its `lastPublishedEndDateTime` (or "never published"), never the query time. Publish history isn't read here; judge from the latest publish and say so.

# 7. Marketing Intelligence pipeline health

Find the MI data space and model. Several models can share the same label (one set per data space), so never pick a model by label; ask Marketing Intelligence which models each data space has. If the user named a data space, or picked one for MI earlier in this chat, reuse it and skip the question, unless they now name a different one: skip the data-space list and read only that data space's `/modeling`, in the mode's first wave. The data space picked for the engagement SQL (see "Data 360 SQL" in SKILL.md) is reused only when its `/modeling` shows usable models; otherwise resolve the MI data space on its own, below. Remember the MI pick separately from the engagement data space, for the rest of the chat. Otherwise read the data spaces in the mode's first wave, since this call needs nothing else:

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/ssot/data-spaces")
```

Then, in one parallel turn, read the MI models for each `Active` data space, using its `name`:

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/marketing-intelligence/<dataSpaceName>/modeling")
```

A data space has usable MI models when `status` is `Completed`, `RequireUpdate` or `UpdateFailure`; `NotInstalled` or any other status means none. A data space without MI still answers with `NotInstalled`, so a `/modeling` read that errors or returns no `status` (any error, including a 404 or `INSUFFICIENT_ACCESS`) means that data space is unreadable, not empty. List each unreadable data space under Not checked ("MI models in <label>: not readable"), and never count it as having none. If the user named a data space, match it on `name` or `label` and use only that one; if it matches none or has no usable models, say so and list the data spaces that do; if its read failed, say its models could not be read. Otherwise:
- **None usable:** when every read succeeded, skip MI and pacing (setup check 3). When any read failed, don't say "no paid media sources connected": put MI and pacing under Not checked, naming the unreadable data spaces.
- **One:** use it and say which: name it in the card header ("MI data space: <label>"; see step 12). When another data space was unreadable, it stays under Not checked, so the choice isn't silent.
- **Several:** ask the user which data space to use, and wait for the answer before any gateway call. When the host offers a multiple-choice question tool, ask with it, one option per data space label; otherwise list them by label as a bulleted list (they are independent options, not an ordered sequence).

Use that response's `customSemanticModelName` as `<miModel>` (it extends the system model, so it carries every table below), or `semanticModelName` when the custom name is null, and the chosen data space's `name` as `<miDataSpace>` in every gateway call below — never hardcode `default`. Then read the latest delivery date and spend per paid source and source object, so a stale stream isn't hidden behind a fresh one from the same source:

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/semantic-engine/gateway",
         headers: { "X-Chatter-Entity-Encoding": "false" },
         queryParams: { "semanticQueryRequest": "{\"source\":\"headless-360\",\"dataspace\":\"<miDataSpace>\",\"semanticModelApiName\":\"<miModel>\",\"structuredSemanticQuery\":{\"fields\":[{\"expression\":{\"tableField\":{\"name\":\"Delivery_Data_Source\",\"tableName\":\"Delivery\"}},\"alias\":\"source\",\"rowGrouping\":true},{\"expression\":{\"tableField\":{\"name\":\"Delivery_Data_Source_Object\",\"tableName\":\"Delivery\"}},\"alias\":\"sourceObject\",\"rowGrouping\":true},{\"expression\":{\"tableField\":{\"name\":\"Delivery_Date_Time\",\"tableName\":\"Delivery\"}},\"alias\":\"latest\",\"semanticAggregationMethod\":\"SEMANTIC_AGGREGATION_METHOD_MAX\"},{\"expression\":{\"tableField\":{\"name\":\"Delivery_Spend\",\"tableName\":\"Delivery\"}},\"alias\":\"spend\",\"semanticAggregationMethod\":\"SEMANTIC_AGGREGATION_METHOD_SUM\"}],\"options\":{\"limitOptions\":{\"limit\":200}}}}" })
```

The payload is a single escaped JSON string in `queryParams`, never a `body`. If it fails with `missing conversion rates`, rerun it without the `spend` field and list MI spend under Not checked.

**This step grades paid media only.** Keep only rows with `spend > 0`; those are paid-media feeds (for example ad file uploads such as `<GoogleAdsFile>.csv` or `<MetaAdsFile>.csv`, source `UploadedFiles`). A row with zero or null spend — e.g. an engagement feed — is **not** paid media, and spend alone decides it: never the source (`UploadedFiles`, `DataCloudTransforms` or any other), since paid feeds can arrive through either; it is data-pipeline/engagement freshness and belongs to step 8, so never grade it as a paid source here (doing so mislabels non-paid data as paid). If you ran the no-spend fallback above, you cannot tell paid from non-paid, so grade nothing here and send the whole step to Not checked.

Mark each paid source and source object: **Healthy** = latest date today or yesterday; **Stale** = 2 to 3 days behind; **Broken** = more than 3 days behind (skill defaults). Always show "data as of". A latest date after today is not fresh: the dates look wrong, so mark it **Stale** with "latest delivery dated <date>, in the future", never Healthy. A source with spend but no delivery date (null `latest`) can't be graded for freshness: list it under **Not checked** as "<source object>: spend with no delivery dates". If two source objects are the same feed duplicated — the same latest date and the same spend, whatever their names — report one **Broken** "duplicate paid source" finding (the fix is to remove the duplicate upload), not two rows that each look fine. An empty result (no rows, or no row with `spend > 0`) means no paid data has landed. It is not an issue and not a status: don't count it in the header, don't badge it Broken, Stale or Healthy, and don't give it a Fix. List it under Not checked as "Paid-media pacing: no paid media data in MI (data space <label>), pacing not computed". MI pipeline run status and last-run time aren't read here; health comes from data dates only. MI rows have no record Id, so they carry no link. A source of `UploadedFiles` is a file upload: its fix is to re-upload the file named in the source object.

# 8. Data freshness

Read the latest email engagement event per source with Data 360 SQL (see "Data 360 SQL" in SKILL.md):

```
dispatch(method: "POST", url: "/services/data/<apiVersion>/ssot/mcp/execute",
         body: { "toolName": "d360_query_sql", "paramsJson": "{\"dataspace\":\"<dataSpace>\",\"input\":{\"sql\":\"SELECT ssot__DataSourceId__c AS source, MAX(ssot__EngagementDateTm__c) AS latest FROM ssot__EmailEngagement__dlm WHERE ssot__EngagementDateTm__c >= '<baselineStart>' GROUP BY ssot__DataSourceId__c\",\"rowLimit\":50}}" })
```

If it returns 50 rows, list "Engagement sources: only the first 50 checked" under **Not checked**. `<baselineStart>` is 28 days before `<windowStart>`, not the window start: a source with no event since the window opened must still return its last event, so it shows as Stale with its date.

Count data streams by status, then read only the ones that failed:

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT DataStreamStatus, ImportRunStatus, COUNT(Id) n, MAX(LastRefreshDate) latest FROM DataStream GROUP BY DataStreamStatus, ImportRunStatus" })
```

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT Id, Name, DataStreamStatus, ImportRunStatus, LastRefreshDate, LastDataChangeStatusErrorCode FROM DataStream WHERE ImportRunStatus IN ('FAILURE','ERROR') OR DataStreamStatus = 'ERROR' ORDER BY LastRefreshDate DESC NULLS LAST LIMIT 50" })
```

Read streams with these queries, not `/ssot/data-streams`: that endpoint returns every stream's full data lake object and field list, which runs far past what the host can read. Each row of the second query is a **Broken** stream, with its error code as evidence. `ImportRunStatus = 'NONE'` means a stream has never run and is not a finding. In the Healthy row, report the rest as a count with the latest refresh from the first query ("Data streams: <n> last runs succeeded · latest refresh <time>"), where `<n>` sums the first query's `n` over rows whose `ImportRunStatus` is a success (not `FAILURE`, `ERROR`, `NONE` or in progress) and `DataStreamStatus` isn't `ERROR`. The status values aren't grounded, so a first-query value outside `SUCCESS`, `NONE`, `FAILURE`, `ERROR`, `ACTIVE`, `INACTIVE` or an in-progress value is neither counted nor dropped: list "Data streams: unrecognised status <value> (<n>)" under **Not checked**. The count includes platform streams that Data Cloud's stream list hides, so it can be higher than the number a user sees there.

Each engagement source from the `ssot__EmailEngagement__dlm`
aggregate above is an email-engagement freshness row with its latest event as data as
of. It is **Stale** when that is 2 or more days old (skill default) while step 2
found a live campaign, else Healthy. Name it by its `ssot__DataSourceId__c` up to
the first `_` (`UmaEngagement_114b…` → UmaEngagement). The read starts at `<baselineStart>`, so a
source with no event since then is not listed; when no source returns while step 2 found
a live campaign, report one **Stale** row, "Email engagement: no events in 28 days".
Otherwise list "Engagement sources with no event since <baselineStart date>" under
**Not checked** (for example "since Sep 15"), so a source silent for longer isn't dropped silently. Refresh history isn't read
here; judge streams from the last-run fields and say so.

# 9. Paid media pacing

Only when step 7 found paid data and returned spend. Read the media buys, which carry the budget, the flight and the campaign:

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/semantic-engine/gateway",
         headers: { "X-Chatter-Entity-Encoding": "false" },
         queryParams: { "semanticQueryRequest": "{\"source\":\"headless-360\",\"dataspace\":\"<miDataSpace>\",\"semanticModelApiName\":\"<miModel>\",\"structuredSemanticQuery\":{\"fields\":[{\"expression\":{\"tableField\":{\"name\":\"Media_Buy_Id\",\"tableName\":\"Media_Buy\"}},\"alias\":\"mediaBuy\",\"rowGrouping\":true},{\"expression\":{\"tableField\":{\"name\":\"Media_Buy_Name\",\"tableName\":\"Media_Buy\"}},\"alias\":\"name\",\"rowGrouping\":true},{\"expression\":{\"tableField\":{\"name\":\"Media_Buy_Campaign_Id\",\"tableName\":\"Media_Buy\"}},\"alias\":\"campaignId\",\"rowGrouping\":true},{\"expression\":{\"tableField\":{\"name\":\"Media_Buy_Start_Date\",\"tableName\":\"Media_Buy\"}},\"alias\":\"start\",\"rowGrouping\":true},{\"expression\":{\"tableField\":{\"name\":\"Media_Buy_End_Date\",\"tableName\":\"Media_Buy\"}},\"alias\":\"end\",\"rowGrouping\":true},{\"expression\":{\"tableField\":{\"name\":\"Media_Buy_Budget\",\"tableName\":\"Media_Buy\"}},\"alias\":\"budget\",\"rowGrouping\":true},{\"expression\":{\"tableField\":{\"name\":\"Media_Buy_Currency\",\"tableName\":\"Media_Buy\"}},\"alias\":\"currency\",\"rowGrouping\":true}],\"options\":{\"limitOptions\":{\"limit\":200}}}}" })
```

Then read spend to date per media buy and source object:

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/semantic-engine/gateway",
         headers: { "X-Chatter-Entity-Encoding": "false" },
         queryParams: { "semanticQueryRequest": "{\"source\":\"headless-360\",\"dataspace\":\"<miDataSpace>\",\"semanticModelApiName\":\"<miModel>\",\"structuredSemanticQuery\":{\"fields\":[{\"expression\":{\"tableField\":{\"name\":\"Delivery_Media_Buy_Id\",\"tableName\":\"Delivery\"}},\"alias\":\"mediaBuy\",\"rowGrouping\":true},{\"expression\":{\"tableField\":{\"name\":\"Delivery_Data_Source_Object\",\"tableName\":\"Delivery\"}},\"alias\":\"sourceObject\",\"rowGrouping\":true},{\"expression\":{\"tableField\":{\"name\":\"Delivery_Spend\",\"tableName\":\"Delivery\"}},\"alias\":\"spend\",\"semanticAggregationMethod\":\"SEMANTIC_AGGREGATION_METHOD_SUM\"}],\"options\":{\"limitOptions\":{\"limit\":200}}}}" })
```

Join the two in memory on the vendor media-buy code: `Delivery_Media_Buy_Id` from the spend query equals `Media_Buy_Id` from the media-buy query (both the vendor's code, e.g. `<MediaBuyCode>`). Always read spend and media buys as these two queries and join them here; don't combine them into one gateway query.

An empty step-7 Delivery response is conclusive for this branch: report "no paid media data in MI" and do not issue either step-9 gateway query. Do not query media buys solely to confirm an already-empty Delivery result. Media buys were then not read, so never say a campaign has no media buys, no budget or no spend; say only that no paid media data was found in MI.

If either gateway read returns 200 rows, it holds only the first 200: list "Media buys: only the first 200 read" (or "Media-buy spend: only the first 200 read") under **Not checked**.

Resolve each media buy's campaign from `Media_Buy_Campaign_Id`, which should be a **Salesforce Campaign Id** (`701…`). Do **not** match on `Media_Buy_Id` — that is the vendor code and is never a Campaign Id, so matching it yields zero. Some orgs fill `Media_Buy_Campaign_Id` with a vendor campaign name instead: a value that isn't a 15- or 18-character Id starting with `701` can't be resolved, so never put it in the query below and never match it to a campaign by name. Such a media buy still shows its spend to date, labelled "Not linked to a Salesforce campaign", and is not paced; count them in one row when there are several. Collect the distinct Campaign Id values and read them directly, at most 100 Ids per query (send several in one turn when there are more):

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
         queryParams: { "q": "SELECT Id, Name, Status, StartDate, EndDate FROM Campaign WHERE Id IN ('<campaignId1>','<campaignId2>', …)" })
```

Pace a media buy when its campaign is live (`Status = 'In Progress'`, `StartDate` today or earlier or blank, and `EndDate` today or later or blank), and take the campaign name from this read. Resolve the campaign here directly — do **not** require it to appear in step 2's inventory, which a media buy's campaign can legitimately miss. A media buy whose campaign resolves but is not live is labelled "media buy on a non-live campaign" and not paced.

- The budget is `Media_Buy_Budget` on each media buy, and only that: never use `Campaign.BudgetedCost`, which is not the paid-media budget. Never treat a null budget as zero.
- Per media buy: flight days = start to end, inclusive; elapsed days = start to today, inclusive, capped at the flight days; expected = budget × elapsed / flight.
- A media buy whose start is after today has not started: label it "Not started", with its start date and any spend to date, and leave it out of the pace. One whose end is before its start has dates that look wrong: label it "Dates look wrong", with both dates and its spend to date, and don't pace it. Never divide by zero flight or elapsed days.
- Per campaign: pace = sum of spend to date / sum of expected. Under 0.85 = behind, 0.85 to 1.15 = on pace, over 1.15 = ahead (skill defaults). Under 3 elapsed days (skill default), show the pace but label it "Too early", not behind or ahead.
- A media buy with no `Media_Buy_Budget` or no dates can't be paced: still show its spend to date, with "no budget set, pacing not computed". A live campaign with no media buys has no paid spend; leave it out of pacing.
- Never add up different currencies; pace each currency separately.
- Pace runs over each media buy's whole flight. If the user asks about "this month", say the pace is flight-to-date, not month-to-date.
- Don't judge pace for a campaign with a media buy whose source object is Stale or Broken in step 7. It still gets a pacing row, with its spend to date, expected and pace "n/a", and the label "Not reliable: <source object> is <status>". Its owner is the Salesforce admin, since the fix is the source.
