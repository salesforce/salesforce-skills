# Segment overlap (Data 360)

Read this file only when the overlap applies: the plan's audience is a segment and a window-conflicting flow (4b/4c) targets a different segment, or two in-window flows target different segments. An actionable-list audience has no Data 360 membership table; its overlap with a segment flow "could not be measured" — do not read this file for it.

These are Data 360 reads (the `data360/segment` and `data360/query` operations), sent through `dispatch` as the SKILL.md rules say, after the user's permission. On a no, skip them and say the overlap "could not be measured".

This adds up to two rounds after round 3 (which brings `FlowRecord.SegmentId`), and runs only after the user allowed Data 360 reads: rounds 4 and 5, in the same turns as any 4f reads of those rounds. In go/no-go, 4c ends in round 4, so these are rounds 5 and 6.

**Round 4** — read each segment by its `marketSegmentId`. `paramsJson` is a JSON-encoded **string**, not a nested object. Send both in the same turn:
```
dispatch(method: "POST", url: "/services/data/<apiVersion>/ssot/mcp/execute",
  body: { "toolName": "d360_segment_get_by_id", "paramsJson": "{\"segmentId\":\"<marketSegmentId>\"}" })
```
Take `segmentMembershipDmo.latestTable` (the current members — never the `historyTable`). Both segments must share that table (same built-on object); if not, say the overlap "could not be measured". **Round 5** — count the members in both, only in A and only in B with one aggregate, the same count `segment-build` uses. The table holds every segment on that object, so filter on `Segment_Id__c` (the **15-character** segment Id) and group on `Id__c`. It returns one row, whatever the segment sizes; never page through members (`d360_segment_member_list`) to count them:
```
dispatch(method: "POST", url: "/services/data/<apiVersion>/ssot/mcp/execute",
  body: { "toolName": "d360_query_sql", "paramsJson": "{\"input\":{\"sql\":\"SELECT SUM(CASE WHEN a > 0 AND b > 0 THEN 1 ELSE 0 END) AS both_ab, SUM(CASE WHEN a > 0 AND b = 0 THEN 1 ELSE 0 END) AS only_a, SUM(CASE WHEN a = 0 AND b > 0 THEN 1 ELSE 0 END) AS only_b FROM (SELECT Id__c, SUM(CASE WHEN Segment_Id__c = '<segA15>' THEN 1 ELSE 0 END) AS a, SUM(CASE WHEN Segment_Id__c = '<segB15>' THEN 1 ELSE 0 END) AS b FROM <latestTable> WHERE Segment_Id__c IN ('<segA15>', '<segB15>') GROUP BY Id__c) t\",\"rowLimit\":1}}" })
```
Report the shared count and both names (counts only, never members or their Ids). Shared **20% or more** of the smaller segment is a **Caution** (audience fatigue); any shared count is noted. If a read fails or returns `FUNCTIONALITY_NOT_ENABLED`, say "segment overlap could not be measured" — **never estimate** it.
