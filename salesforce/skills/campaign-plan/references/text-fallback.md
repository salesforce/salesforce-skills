# Text — fallback only, never after a successful `display_widget`

Read this file only when `display_widget` is unavailable or errors. Return the plan window used, then the plan items as a table (Item, Role, Start, End; "no end date" for a null `EndDate`), explicitly state `Campaign: Planned · inactive` when the queried Campaign is planned with `IsActive = false`, then the audience line, the budget line, the window conflicts and the baseline note (labeled benchmark/proxy/none, or "could not be measured" when the user said no to Data 360 reads) as short lists, and a link to each record (`https://[instanceUrl]/lightning/r/[SObjectType]/[Id]/view`). For a create, show the preview and stop for approval (a preview whose fields could not be confirmed names them and asks for no approval); for a go/no-go, lead with the verdict, list each check with its status (Pass, Warning, Blocker or Not checked) and end with the 5c hand-offs as a `Next step | Skill` list.
```
# Campaign Plan — <WINDOW_START> to <WINDOW_END>
<N> items on the plan.

| Item | Role | Start | End |
| --- | --- | --- | --- |
...

**Audience:** <list or segment name> (<existing list | segment>, <n> members)
**Budget:** <planned> of <ceiling>
**Conflicts:** ...
**Baseline:** <open/click rates> (benchmark (Marketing Intelligence, last 180 days), <n> sends; plus the segment benchmark rates and sends when 4f found them) — or <proxy value> (proxy, not a benchmark)
**Insights:** <up to 3 Slack insights, each labelled by channel> — omit the line when the Slack connector was not read
```
