# Your Sales Intelligence

Load this reference only for an explicit dashboard build or a requested refresh of the existing dashboard. A first-run chooser does not use it. A direct request and a request after the chooser use the same procedure.

## Select the operation

- **`build`** is an explicit request to build Your Sales Intelligence. Create it if absent, or use the existing artifact's update path once its settings can be preserved. Do not create a duplicate. Only use a create call when absence is verified or the host's documented create contract guarantees it will refuse a duplicate ID without replacing anything.
- **`refresh-existing`** targets the current user's established artifact only. Verify it by its stable ID, `your-sales-intelligence`, through the host's artifact capabilities or trusted state from this session. An absent artifact is a no-op. Unconfirmed existence is a stop. Never call create, rename, delete, or use an upsert in this mode.

Resolve the host's artifact capabilities before any Salesforce read or template work. Check for actual create, update, and in-place refresh tools as relevant to the selected operation. If the necessary capability is unavailable, explain that limitation and stop immediately. Do not read Salesforce, the plugin manifest, or the HTML template on that exit. The exact ID is machine-managed in the existing HTML template's `@h360-artifact-id: your-sales-intelligence` stamp. A renamed display title does not change the ID. When the host cannot create or update the requested artifact, tell the user which capability is missing. A scratch HTML file or browser preview is never a substitute.

### Preserve the existing view when updating

Use an in-place host refresh that retains the artifact's HTML and settings if available for the confirmed ID and current Salesforce identity. Otherwise rebuild from the shipped template and call the update capability only when the current view is known to use that template and you can retain its existing settings. Use current host-exposed state or state verified for this exact artifact and owner earlier in this session. Preserve the user's quota, fiscal year start, mapping overrides, and other customizations, including intentional empty values. Apply a change the user explicitly requested. Treat an absent setting and a confirmed `null` as different states. A default or a guessed value never proves the incumbent value.

Some Cowork hosts expose a description and ID without exposing the HTML or settings. In that case an existing artifact identity alone does not make a rebuild safe. If current settings or customizations cannot be preserved and an in-place refresh is unavailable, leave the existing view intact and report that it could not be safely refreshed. The dashboard's own Refresh button updates live Salesforce data without changing the view. Do not report a refresh from a generated local file.

## Verify Salesforce identity and connector

Use the `dispatch_readonly` from the Salesforce connector configured for this installed plugin. The artifact can call only the exact fully-qualified read-only tool you successfully used in this session. Never infer a connector ID or reuse a tool name from stale artifact settings. Use the main skill's optional `skillName` attribution when the tool advertises it.

If this session already verified the running Salesforce user's ID and name on that connector, reuse them. A chooser or direct request with only the name needs this read first:

```
dispatch_readonly(method: "GET", url: "/services/data/v66.0/graphql",
  queryParams: { "queryInput": "{\"query\":\"query { uiapi { currentUser { Id Name { value } UserRole @optional { Name { value } } } } }\"}" })
```

If an optional field makes the query fail, retry once with only `Id` and `Name { value }`. Require a valid 15- or 18-character Salesforce User ID and the name. Verify the existing artifact belongs to the same Salesforce user before making an update. If the identity cannot be confirmed or disagrees, stop. Save the exact successful tool name as `DISPATCH_TOOL` and the user ID as `OWNER_ID`. These are the only connector and account identity values to inline.

For a new build, use the user's verified first name, verified role or "not set", stated numeric annual quota or `null`, and a verified fiscal-year start month or `1`. The template's closed-won view works without quota. Use the incumbent settings for an update, following the preservation rule above.

## Ground the Opportunity fields for the template

Reuse the highest org REST version from the current Configure session. If it is unknown, call `dispatch_readonly(method: "GET", url: "/services/data/")` and select the highest returned `vNN.N` as `<apiVersion>` before version-dependent reads.

Reuse a field map already verified in this session against the same Salesforce identity. For a new map, reuse an Opportunity ID already verified in the user's open book. Otherwise get one accessible ID for layout metadata only:

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/query",
  queryParams: { "q": "SELECT Id FROM Opportunity ORDER BY LastModifiedDate DESC LIMIT 1" })
```

Read its Full/View layout. Use the returned `fields` keys as the allowed field names. This layout read only resolves field mappings. It does not supply any pipeline records to the artifact.

```
dispatch_readonly(method: "GET", url: "/services/data/<apiVersion>/ui-api/records/<OPP_ID>",
  queryParams: { "layoutTypes": "Full", "modes": "View" })
```

| Concept | Standard field | Fuzzy API-name match |
|---|---|---|
| `name` | `Name` | `/name/i` |
| `stage` | `StageName` | `/stage/i` |
| `amount` | `Amount` | `/amount\|value/i` |
| `probability` | `Probability` | `/prob/i` |
| `closeDate` | `CloseDate` | `/close.?date/i` |
| `lastActivity` | `LastActivityDate` | `/last.?activity\|activity.?date/i` |
| `nextStep` | `NextStep` | `/next.?step/i` |

Prefer the standard field when visible, except for `nextStep`, which prefers a matching custom field. Choose only an observed field appropriate to the concept and type. Omit unresolved keys so the template can use its standard defaults and drop inaccessible fields at run time. A known, intentionally disabled next-step setting is `"nextStep": ""`.

If a successful ID read has no row and there is no layout to read, use the bounded Opportunity ObjectInfo projection:

```
dispatch_readonly(method: "GET", url: "/services/data/v65.0/graphql",
  queryParams: { "queryInput": "{\"query\":\"query { uiapi { objectInfos(apiNames: [\\\"Opportunity\\\"]) { fields { ApiName label } } } }\"}" })
```

Apply the same mapping rule to `fields[].ApiName` with `label` as supplemental evidence. A failed read supplies no mapping evidence and never sets a verified incumbent override to empty. The existing template checks Salesforce field visibility at render time, retains its owner-scoped SOQL, and drops a signal whose columns are unavailable.

## Build the HTML

Use the installed `skills/configure/your-sales-intelligence.html` sibling of the references directory. Resolve its absolute path from the exact skill/reference loaded this session. When the host supplies `CLAUDE_PLUGIN_ROOT`, use it only if it points to this same installation. Never switch to a different installed version. Build into a fresh scratch file. Do not inline or re-author the template.

Write a scratch JSON input with these keys using the host's file-write capability: `dispatchTool`, `ownerId`, `identity` (`userName`, `role`, `quota`, `fyStartMonth`), `fieldMap`, and `pluginVersion`. The version comes from this installation's plugin manifest (or the build's stamped version where the manifest is unavailable). Then run this block with three quoted path arguments: the input JSON you wrote, the verified template, and a new scratch output path. Pass paths as arguments and the values via JSON, never as shell or Python code.

```bash
python3 - "$ysi_input_path" "$ysi_template_path" "$ysi_output_path" <<'PY'
import json
import pathlib
import sys

input_path, template_path, output_path = map(pathlib.Path, sys.argv[1:])
values = json.loads(input_path.read_text(encoding="utf-8"))

def js_literal(value):
    return (json.dumps(value, ensure_ascii=True, allow_nan=False)
            .replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"))

html = template_path.read_text(encoding="utf-8")
assert "@h360-artifact-id: your-sales-intelligence" in html
replacements = {
    'var DISPATCH_TOOL = "__DISPATCH_TOOL__";': ("DISPATCH_TOOL", values["dispatchTool"]),
    'var OWNER_ID = "__OWNER_ID__";': ("OWNER_ID", values["ownerId"]),
    "var IDENTITY = __IDENTITY__;": ("IDENTITY", values["identity"]),
    "var FIELD_MAP = __FIELD_MAP__;": ("FIELD_MAP", values["fieldMap"]),
    'var PLUGIN_VERSION = "__PLUGIN_VERSION__";': ("PLUGIN_VERSION", values["pluginVersion"]),
}
for marker, (variable, value) in replacements.items():
    assert marker in html, marker
    html = html.replace(marker, f"var {variable} = {js_literal(value)};")
for marker in ("__DISPATCH_TOOL__", "__OWNER_ID__", "__IDENTITY__", "__FIELD_MAP__", "__PLUGIN_VERSION__"):
    assert marker not in html, marker
with output_path.open("x", encoding="utf-8") as output:
    output.write(html)
PY
```

If no shell is available but the host exposes file-copy/edit, copy the template to the scratch path and make the same five JSON-literal substitutions, preserving the machine stamp. Never paste the whole file into chat.

## Register the HTML

Call the selected host artifact capability with stable `id: "your-sales-intelligence"`, the scratch file as `html_path`, and `mcp_tools: ["<DISPATCH_TOOL>"]` with exactly the verified tool name inlined. For create use description "Your live sales intelligence view". For update retain the incumbent's title/description and use a short update summary if the tool asks for one. Check the tool result before reporting success. If create reports an ID collision, continue only through the verified incumbent update path above. Never respond to a refresh miss by creating.

On a successful user-requested build or update, reply:

> Your Sales Intelligence is ready — take a minute to review it. This is just a starting point, though: swap in different data, rework the layout or restyle it completely. Let me know what you'd like to change.

On `refresh-existing`, return the actual outcome to the caller: refreshed, unchanged because absent, or could not safely refresh with the specific reason.
