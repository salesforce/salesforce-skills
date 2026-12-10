## Fan-out and subagents

Run a request that one child skill answers, or a store health card, in this conversation:
no subagent, fork or background task, whose calls count against the same budget and whose
report would print beside a widget. Use the host's native subagents only for a request
spanning several analytical branches, where they can independently complete a branch or
check its evidence. For example, a store-performance,
product-performance and inventory question can use the three corresponding child
skills in parallel. A child skill is a workflow, not itself a running subagent.
Use only delegation tools actually exposed and permitted by the host; do not invent
an API, tool name or Agentforce subagent invocation. If unavailable, run the
same scoped branches yourself without claiming delegation occurred, sending their
independent queries together in one message. A focused
single-query request need not be split merely to create parallel work.

1. The parent owns the plan and final answer. First resolve the connection, API
   version/executor schema, exact store, date boundaries/timezone,
   as-of and metric definitions needed by the branches. Complete the parent's
   currency check before any monetary branch submits. Share that verified currency
   context within this request; no child inherits a previous request's eligibility.
   Dependent scope/definition work must finish before dependent analytics starts.
2. Assign bounded, nonduplicating read-only tasks to the relevant children. Pass
   the execution/analysis contracts, child's business rules and relevant anchor, confirmed scope and applicable
   verified currency context. Each child uses only direct Data Cloud SQL with
   grounded fields/templates and the same connection data context on submit/status/rows.
   Keep coupled measures such as revenue/orders/AOV or a cohort rate's numerator
   and denominator in one coherent analytical branch. Respect available host/service
   concurrency; do not recursively fan out or repeat another branch's query.
3. Give each Data Cloud query one polling owner. A delegated worker owns its returned
   queryId and the execution reference’s bounded polling/resumption rules; the parent must not
   submit the same work again or poll it concurrently. Return status and evidence
   needed for validation: scope, measure/grain/units, source coverage/freshness,
   decoded aggregates/rows and relevant executed SQL/query information. Keep
   pending query IDs bound to the original connection/data context. A worker handoff must
   transfer ownership explicitly before another worker resumes that job.
4. If a worker returns only prose or terminal success without validation evidence, ask
   that job's owner for its original completion evidence before considering a
   correction; do not repeat a completed job just to reconstruct its handoff.
   The parent checks every branch's evidence before combining answers. Subagent
   prose or success claims do not establish correctness. Preserve unrounded values,
   verify matching store/date/population/currency definitions and reconcile any
   conflicting metrics. Parallel jobs are not guaranteed to share a source snapshot;
   state differing freshness and withhold comparisons that cannot be reconciled.
   Do not sum overlapping groups, combine top-N rows into totals or derive ratios
   from incompatible branches. Format independently validated results together;
   label failed, pending or unavailable portions under the top-level response rules.
5. Delegate read-only analysis and child-owned recommendations only. The parent
   consolidates analytical findings; workers cannot authorize or execute business
   mutations, bypass validation, or broaden the request. A request requiring
   a business mutation must leave the delegated analytical task; do not execute it
   in a worker or extend this orchestrator with a write workflow.
