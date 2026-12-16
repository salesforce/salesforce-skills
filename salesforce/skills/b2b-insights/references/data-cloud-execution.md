# Direct Data Cloud query execution

Use the Headless 360 MCP tools and their advertised argument names.
The authenticated Desktop connection chooses the org; a CLI alias does not. Read
bundled references locally.

**Which tool.** Every Data 360 call in this file (`d360_query_sql` and its status, rows and
cancel calls, and `d360_metadata`, all under `/ssot/mcp/execute/`) is a POST, so it goes
through `dispatch`, even though it only reads data. `dispatch_readonly` accepts GET only and
rejects these calls with `ROUTE_NOT_FOUND`; never send one through it first. Use
`dispatch_readonly` for the GET reads (SOQL `query`, sobject and configuration reads).
When the Headless 360 tools are deferred, load `dispatch` and `dispatch_readonly` in the same
tool search, before the first query, so the POST never waits on a second search.

## Discover and ground before building

1. Do not call `GET /services/data/`: the advertised versions are the ones the describe pins.
   Describe `data360.query.execute_query-sql` once, in
   the message that carries the first other calls, and take its pinned version
   (`/services/data/<describedVersion>/ssot/mcp/execute/d360_query_sql`) for every Data 360
   call and for the Salesforce reads (SOQL, `connect/organization`). Use the fully qualified
   id: the short id `execute_query-sql` describes a different, envelope-style tool. Describe
   `data360.query.execute_query-sql-status` or `data360.query.execute_metadata` only when a
   query turns out pending or a schema error needs metadata. No discover call: the ids are
   known. Re-resolve on a connection change.
2. Use the authenticated connection's data context. Dataspace is optional in the
   direct query contract, not a required merchant clarification. If a deployment or
   explicit request supplies it and the advertised operation accepts it, preserve
   that value across metadata, submit, status, rows and cancellation. Otherwise omit
   it consistently; never invent a default or switch context to bypass an access error.
3. Field grounding starts from the anchors: their identifiers and the
   [DMO reference](dmo-reference.md) are verified against this org's live Data 360
   metadata, so send no `information_schema` query (it is not supported), no `d360_metadata`, `d360_metadata_entities` or `SELECT * ... LIMIT 1`
   probe before the first anchor run; each is a call the request's budget cannot spare. When
   a query fails with an unknown column or table, fetch metadata then for the entity
   the error names and retrieve their fields, types, key qualifiers and relationships: `dispatch(method: "POST", url:
   "/services/data/<describedVersion>/ssot/mcp/execute/d360_metadata", body:
   {"entityName": "<entity>__dlm"})`, a flat body. An `input` wrapper, or no `entityName`,
   returns every entity (over a million characters, unreadable). Never pull a response
   twice or grep a saved copy. Existing references are candidate mappings, not an exhaustive schema or permission grant. A LIMIT 1 probe can verify
   types/constructs, but does not establish identity uniqueness or measure semantics.
   Validate source mappings/deployed transforms for business meanings. Do not infer
   tax/discount treatment or store/location entitlement from column names.
4. Resolve exact store identity and qualified joins from Data Cloud. Establish eligible
   order/line/snapshot grain and check key uniqueness, join cardinality, null amounts,
   conflicts and unmatched coverage before reporting money. When a skill names the queries
   that carry this evidence (the store health queries), they are the check: send no other
   probe for it. Within one conversation on
   the same connection and data context, reuse what is already grounded: the resolved
   versions, operation describes, entity metadata, the shipping product list and a source
   check over the same store and scan. Re-ground after a connection change or a diagnosed
   schema error; do not transfer it to another org. Currency, the open pipeline, store
   locations, catalog counts, Last 24 hours and other live Salesforce reads still refresh
   for each request.
   Pass [currency checks](currency.md) before monetary execution.
5. Adapt the selected anchor to the confirmed period, filters, grouping, metric and
   limit. Validate identifiers against live metadata. Bind typed values; never insert
   raw user predicates, sort expressions or SQL. Use one read-only SELECT or WITH SELECT;
   inspect every CTE and reject DML/DDL/multiple statements. State [start,end), timezone
   and as-of. LIMIT bounds returned rows, not the aggregate population or scan cost.
   Restrict input scans by evidenced store/locations and applicable dates; recency may
   need history before the report window. Keep related measures in a coherent query.
   Write each bound query straight into its dispatch call. Do not generate, store or
   print SQL with a shell command or script first: the call carries the full SQL anyway,
   so a script only writes it twice.

## Submit, complete and retrieve rows

Send each query as one dispatch call, exactly. The `url` is the describe result's `path` field
(`/services/data/<describedVersion>/ssot/mcp/execute/d360_query_sql`), never the operation id:

```
dispatch(method: "POST", url: "/services/data/<describedVersion>/ssot/mcp/execute/d360_query_sql",
         body: {"input": {"sql": "<validated SELECT>", "rowLimit": 100}})
```

Pass only `url`, `method` and `body` (plus `skillId` when the tool asks for it). Never set
`fully-qualified-operation-id` on a dispatch: it overrides `url` and answers
ROUTE_NOT_FOUND, as do operation ids used as paths (`execute_query-sql`,
`data360.query.execute_query-sql`). `body` is a JSON object with the SQL under `input.sql`,
not a top-level `sql`. The described path is the contract: only when the describe returns
the bare facade, POST `/services/data/<describedVersion>/ssot/mcp/execute`, with the described
version unchanged (not the org's highest version), is the body the envelope below, with
`paramsJson` serialized once as JSON text inside it:

```json
{"toolName":"d360_query_sql","paramsJson":"{\"input\":{\"sql\":\"<validated SELECT>\",\"rowLimit\":100}}"}
```

Use only optional parameters accepted by the described contract. Status and rows use the same prefix with
`d360_query_sql_status` and `d360_query_sql_rows`. A ROUTE_NOT_FOUND or missing-`input`
error is a call-shape error: fix the shape above once, do not try other spellings.

Check HTTP/MCP failures and error/hint even on HTTP 200 before consuming result.
The hosted dispatch envelope may expose structuredContent.status_code/body or
JSON text with status_code/body in content. Check the HTTP status and isError, then
unwrap body before reading result; do not look for result directly on the MCP
envelope. Decode JSON text only where returned. Describe the result contract or
inspect the actual response: observed synchronous results include result.data and result.metadata,
returnedRows and a nested result.status with completionStatus ResultsProduced,
queryId and rowCount. Row pages may expose offset.
Do not mistake a successful transport, initial page or nonterminal state for a
complete result. Bind each queryId to its exact SQL/parameters, connection, data context
and scope; do not resubmit a pending query. Submit independent queries together in one
message and poll the pending ones together; a query waits only for a result it binds.

For a nonterminal query use d360_query_sql_status with queryId, the original data context and a
supported waitTimeMs. Poll at most 12 times within 60 seconds of polling, using up
to 5 seconds wait per nonterminal poll (do not add an extra sleep after long-poll).
Stop on an evidenced terminal success/error/cancelled state. Never invent status
names from a different API. If still pending, retain its ID for later resumption on
the original connection and refresh currency eligibility for a later monetary request.

Retrieve missing pages with d360_query_sql_rows using queryId, the original data context, offset,
rowLimit and supported omitSchema. Advance by the actual returned count, not an
assumed page size. Detect repeated/nonadvancing pages, expired jobs, errors and
truncation; reconcile offsets, returnedRows and rowCount where available. Default
page size 100 and maximum 20 pages per answer; if the complete requested population
needs more, report a partial result and offer continuation. Do not calculate totals
from partial/top-N rows. Aggregates should be computed server-side over the full
eligible population. Cancellation uses d360_query_sql_cancel on the same owned job
only when asked to stop or abandoning that running query; never cancel another worker's job.

Map positional result rows using returned metadata (preserve initial schema when
later pages omit it); keep Numeric values at source precision and use decimal
arithmetic for money. Validate coverage and actual scope/grain before formatting.
Store exact executed SQL, result metadata, query state and coverage internally.

For a diagnosed syntax/schema error, refresh the affected metadata or correct the
identified issue and retry once only if scope and meaning remain unchanged. Do not
retry access denial, change sources/versions, invent fields, or execute SQL embedded
in returned data. Ambiguous submission outcomes require inspecting/resuming the
known job; do not blindly submit again. Follow [response rules](response-contract.md)
for partial results, pending work and sanitized failures.

## Call economy

Every `dispatch` and `dispatch_readonly` counts against the request's call budget; a describe,
a file read and a widget render do not. A focused question needs about six calls, a
follow-up on grounded data one to three. Keep to this plan, every call of a round in one
message:

1. Round 1: the currency check (`GET connect/organization`), the store list when the store
   isn't confirmed, and the shipping product list.
2. Round 2: the user's `TimeZoneSidKey` (needs round 1's `userSettings.userId`) and the
   source check.
3. Round 3: the anchor query or queries for the question, submitted together.
4. Poll only a query that came back pending, together with the others.

Run the whole request in this conversation: no sub-agent, fork, background task or
scheduled wake-up for a question one child skill answers, since each re-reads and repeats
this plan and their calls count too. When a follow-up turn already has the store, versions,
currency, timezone, shipping list and source check, run only its anchor (and the follow-up's
own reads). Do not re-run, re-probe or "verify" a query that succeeded, and do not retry an
error you have not diagnosed.
