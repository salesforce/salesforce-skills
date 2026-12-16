# Library: inline publishing (fallback)

Take every parameter name for the artifact tools from the loaded tool's own schema, not from this file: the names below match today's tools, but the schema wins if they differ.

Read this only when the database edition can't run: the session has the legacy `create_artifact` / `update_artifact` tools, or has the `Artifact` tool but no way to write a page's database (no `ArtifactData` tool, and no `write_db` action on the `Artifact` tool). If the `Artifact` tool has `read_db` / `write_db`, go back to SKILL.md's database edition instead. Everything below rebuilds and republishes the whole page on every moment, which is slower. It uses `library_inline.py` and `library-inline.html` (the pre-database page), never `library.py` or `library.html`. Where SKILL.md's `ARGS` table names `page`, use `install`, and include `"tool"` (the fully qualified `dispatch_readonly` tool name) on every call. Skip SKILL.md's version check: this edition rebuilds the page from the newest `library-inline.html` on every run. A `progress` event prints `progress skipped`: this page can't show a live progress screen, so there is nothing to publish for it.

**Build and publish the Library with `library_inline.py`.** The page itself (`library-inline.html`, beside this skill) reads cadences, templates, and call scripts from Salesforce on its own, so you never query the org to build it and never type HTML. `library_inline.py` fills in two things: the connector tool the page calls, and a small state block (Proposed cadences, removals, recorded entry rules, what to open next, and a refresh marker). It rebuilds the page from the newest `library-inline.html` on every run, which also upgrades an older Library in place. Load the artifact tools in the same ToolSearch as the Salesforce tools (see "Artifact tools" below). **Never Read `library-inline.html` or retype it**; the only content you type is the args JSON (and, on Path B, the two values in the conversion script).

First write the moment's args (`ARGS` below) as JSON to `selib-args.json` in the working directory with your file-writing tool, not through the shell, so names and template copy with quotes or backslashes arrive intact. Then run this command from that working directory every time in a conversation (it keeps this conversation's state in `./selib-state.json`), filling in only the skill's base directory:

```bash
python3 -I "<this skill's base directory>/library_inline.py" selib-args.json
```

When the artifact tools only accept files under one folder (for example `/mnt/user-data/outputs/`), follow SKILL.md's "Use a private working folder": run the commands in a folder inside it, but write `selib-args.json` and `selib-labels.json` to a folder outside it that's yours alone (such as `/home/claude/selib/`) and pass their full paths.

If `<this skill's base directory>/library_inline.py` doesn't exist (e.g. in Cowork's sandbox), find it once with `ls /sessions/*/mnt/.remote-plugins/*/skills/cadence-sequence-management/library_inline.py` and use that directory for the rest of the conversation. The page already waits for Salesforce after a save instead of showing the browser's cached copy, so don't patch or edit the printed page.

**Language.** Follow SKILL.md's "Library language". Pass `lang` (the rep's language tag, `"en"` for English) on the first run in a conversation; for a rep who writes in another language than English, also pass `labels` (the path of `selib-labels.json`, every key translated; its full path when it sits outside the outputs folder, as with `selib-args.json` below). Later runs reuse them (the script keeps them in `./selib-l10n.json`), so omit them after that; pass them again only to change the language. Props text follows the same rules as in SKILL.md.

It prints `sales-engagement-library <html path> <what it did> language <lang>`. Then publish it with whichever artifact tool this session has (see "Artifact tools" below).

#### Artifact tools: detect once, then pick a path

At the start of the run, load the artifact tools in the same ToolSearch as the Salesforce tools (search `select:list_artifacts,create_artifact,update_artifact` and `Artifact`). Use the first path that is present, and use it for the rest of the conversation:

1. **Legacy artifact tools** (`create_artifact` / `update_artifact`, optionally `list_artifacts`) → Path A.
2. **The `Artifact` tool** (publishes a page with `action: "publish"`) → Path B.
3. **Neither** → no widget. Use the text fallback (Step 4 tables, Step 6 text). This is the only case that renders the proposal or result as text.

"An artifact tool is present" anywhere in this skill means Path A or Path B is available. If the chosen path's publish call errors, or `library_inline.py` can't run (no `python3`, or no shell to run it), use the text fallback for that step.

**Path A: legacy artifact tools.**

1. Call `list_artifacts` (once per conversation; reuse the answer).
2. If an artifact with id `sales-engagement-library` exists, call `update_artifact({ "id": "sales-engagement-library", "html_path": "<printed path>", "mcp_tools": ["<tool>"], "update_summary": "<what changed, e.g. Proposed: Q4 Enterprise Outbound>" })`.
3. If it doesn't exist, this is the rep's **first use**: call `create_artifact({ "id": "sales-engagement-library", "html_path": "<printed path>", "mcp_tools": ["<tool>"], "description": "Sales Engagement Library: every cadence, Lightning email template, and call script in the org, with in-progress cadences." })`, then add the first-use line (below).

If `list_artifacts` isn't available, call `create_artifact` on the first run in a conversation and `update_artifact` after that.

**Path B: the `Artifact` tool.** The page `library_inline.py` writes calls Salesforce the legacy way (`window.cowork.callMcpTool`). Pages published with the `Artifact` tool reach connectors through the `mcp` runtime capability instead, so convert the page before publishing:

1. **Get the connector's display name.** Find the server whose `dispatch_readonly` tool you are using (the `<id>` in `mcp__<id>__dispatch_readonly`) and note its display name (e.g. "Agentforce Sales"), the way SKILL.md's "Publish the page" step 1 does: from the `artifact-capabilities` skill when it's available, otherwise from the name this session gives that server, after calling `Artifact` with `action: "capabilities"`. Use that name, never the id. If none can be found, use the text fallback for this step.
2. **Convert the page.** Run this from the same working directory, right after `library_inline.py`. Fill in only `PRINTED_PATH` and `SERVER`; copy the rest exactly. It swaps the connector call to `claude.use("mcp")`, sends one read before the rest so the connector grant settles, retries transient "not confirmed" errors, adds Try again / Check permissions buttons to the error box (worded from the page's labels, so they follow its language), and strips the document skeleton (the `Artifact` tool adds its own). It writes `sales-engagement-library.html` beside the printed file.

```bash
python3 - <<'PY'
import pathlib, re
PRINTED_PATH = "<printed html path>"
SERVER = "<connector display name>"
src = pathlib.Path(PRINTED_PATH); h = src.read_text()
def rep(a, b, rx=False):
    global h
    n = len(re.findall(a, h)) if rx else h.count(a)
    assert n == 1, "library-inline.html changed; can't convert: " + a[:50]
    h = re.sub(a, lambda m: b, h) if rx else h.replace(a, b)
rep(r'const TOOL = "[^"]*";', 'const MCP_SERVER = ' + repr(SERVER).replace("'", '"') + ', MCP_TOOL = "dispatch_readonly";\nlet _mcpP = null; const getMcp = () => (_mcpP ||= (window.claude?.use ? window.claude.use("mcp") : Promise.resolve(null)));', rx=True)
rep('''  const r = await window.cowork.callMcpTool(TOOL, args);
  if (r.isError) throw new Error(r.content?.[0]?.text || t("errConnector"));
  const p = r.structuredContent ?? JSON.parse(r.content[0].text);''', '''  const mcp = await getMcp();
  if (!mcp) throw new Error(t("errNoConnector", { server: MCP_SERVER }));
  let r;
  for (let attempt = 0; ; attempt++){
    try { r = await mcp.callTool(MCP_SERVER, MCP_TOOL, args); break; }
    catch (err) {
      const msg = String(err?.message || ""), code = String(err?.code || "");
      const transient = err?.retryable || /confirm|pending|not.?ready|not.?connected|retry/i.test(msg + " " + code);
      if (transient && attempt < 4){ await new Promise(res => setTimeout(res, 800 * 2 ** attempt)); continue; }
      const e2 = new Error((msg || t("errConnector")) + (code ? ` (${code})` : "")); e2.code = code; throw e2;
    }
  }
  const unwrap = x => { if (x == null) return x; if (typeof x === "string") { try { return JSON.parse(x); } catch { return x; } } if (x.status_code != null || x.body) return x; if (x.payload !== undefined) return unwrap(x.payload); if (x.structuredContent) return unwrap(x.structuredContent); if (Array.isArray(x.content) && x.content[0]?.text != null) return unwrap(x.content[0].text); return x; };
  if (r?.isError) throw new Error(r.content?.[0]?.text || t("errConnector"));
  const p = unwrap(r);''')
rep('''  const W = `CreatedDate <= ${stamp}`;
  const [cads,''', '''  const W = `CreatedDate <= ${stamp}`;
  const org0 = await soql(`SELECT Id, Name FROM Organization`);
  const [cads,''')
rep('''    soql(`SELECT Id, Name FROM Organization`),
''', '''    Promise.resolve(org0),
''')
rep('''${D ? " " + th("errStale") : ""}</div></div>`''', '''${D ? " " + th("errStale") : ""}</div><div style="display:flex;gap:8px;margin-top:6px"><button class="btn" data-act="retry">${th("tryAgain")}</button><button class="btn" data-act="perms">${th("checkPerms")}</button></div></div>`''')
rep('''  else if (a === "close") closeDrawer();''', '''  else if (a === "close") closeDrawer();
  else if (a === "retry") refresh();
  else if (a === "perms"){ (async () => { try { const pm = await window.claude?.use?.("permissions"); if (pm?.request) await pm.request(["mcp"]); else if (pm?.manage) await pm.manage(); } catch {} refresh(); })(); }''')
h = re.sub(r'^<!doctype html>\s*<html[^>]*>\s*<head>\s*<meta charset="utf-8">\s*<meta name="viewport"[^>]*>\s*', '', h)
h = h.replace('</head>\n<body>\n', '', 1)
h = re.sub(r'</body>\s*</html>\s*$', '', h)
assert "cowork.callMcpTool" not in h and "<head>" not in h
out = src.with_name("sales-engagement-library.html"); out.write_text(h); print(out.resolve())
PY
```

3. **Publish.** Publish the converted file with the `Artifact` tool. Keep the same file path for every publish in a conversation; that keeps the URL.
   - **First publish in this conversation:** call `Artifact` with `action: "list"` (once per conversation) and look for an artifact titled "Sales Engagement Library".
     - **It exists:** call `action: "read"` on its URL first (a publish to an artifact this conversation hasn't read is refused). Then publish with `url` set to it, `file_path` set to the converted file, and `capabilities: { "mcp": { "servers": [{ "server": "<connector display name>", "tools": ["dispatch_readonly"] }] }, "db": {} }`. Keep `"db": {}` even though this page doesn't use it: a `capabilities` object replaces everything stored, and without `db` a Library built by the database edition loses its database.
     - **It doesn't exist:** this is the rep's **first use**. Publish without `url`, with the same `file_path` and `capabilities`, `icon: "library"`, and `description: "Sales Engagement Library: every cadence, Lightning email template, and call script in the org, with in-progress cadences."` (pass `icon` and `description` only if the tool's schema has them). Then add the first-use line (below).
   - **A publish refused because the live page was copied into the container** (a path such as `…/artifacts/<id>/index.html`): copy the whole converted file over that copy with the shell (`cp sales-engagement-library.html <that path>`), since the rebuilt page replaces everything in the live one, then publish that path with the `url` and the same `capabilities`. Never patch the copy by hand, and never retry the refused file unchanged.
   - **Later publishes in this conversation:** the same `file_path`, no `url`, no `icon`, and the same `capabilities` as the first publish (same server name, `mcp` and `db` together), so the page and its stored declaration always name the same connector.
   - The first time the rep opens it, the page asks them to allow the connector. Say so in one line only on first use: "The first time you open it, allow the Salesforce connector so it can load your data."

**Both paths.** On first use, add the setup explanation to your reply, before the step's usual closing lines (for a proposal, before the "Defaults I used" bullets). Start with: "I set up your Sales Engagement Library. It's a home for all your cadences, email templates, and call scripts, including ones still in progress." End the setup explanation with: "When you build cadences, you'll be able to preview them here in the Library before anything is saved to Salesforce." Don't explain further or wait; carry on with the request. Never create a second Library, and never create a per-cadence artifact. The files written are scratch input to the publish call, even in an outputs folder; do not open, preview, present, or share them (no `present_files` or similar call). Don't paste the Library's URL unless the rep asks.

**`ARGS` by moment.** Every call includes `"tool"`: the fully qualified name of the `dispatch_readonly` tool you are using in this conversation (e.g. `mcp__<server>__dispatch_readonly`). The page calls that tool to read Salesforce, so it must be exact.
