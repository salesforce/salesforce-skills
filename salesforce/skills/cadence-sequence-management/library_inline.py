#!/usr/bin/env python3
"""Sales Engagement Library, inline edition: for sessions without the ArtifactData tool
(the legacy create_artifact / update_artifact tools, or Artifact alone). The state is
written into the page, and the page is republished on every change.

The page (library.html, beside this script) loads cadences, email templates and call
scripts from Salesforce by itself. This script only fills in two things:
  - the connector tool the page calls (the fully qualified dispatch_readonly name), and
  - a small state block: Unsynced cadences, removals, recorded auto-enroll rules,
    what the page should open next, and a refresh marker.

Every run rebuilds the page from the newest library.html, so a skill update upgrades
the user's Library automatically. State written in this conversation is kept in
./selib-state.json (scratch); the page merges each write into the browser's saved
copy, so entries from earlier conversations survive.

Usage:  python3 library_inline.py selib-args.json     (a file holding the args JSON; preferred)
        python3 library_inline.py '<json args>'
  op: install | propose | saved | focus | enroll-rule | clear-rule | discard | progress
  tool: fully qualified dispatch_readonly tool name (required)
  propose:     props (the cadence widgetProps), draftKey, [editsId, editsName, description, chatTitle]
  saved:       draftKey (if it was proposed), cadenceId, name, steps (main-track action step count),
               lastModified, [update true], [rule {entry, via}]
  focus:       key ("cad:<Id>" | "tpl:<Id>" | "cs:<Id>"), [refresh true]
  enroll-rule: cadenceId, rule {entry, via}
  clear-rule:  cadenceId   (the auto-enroll automation was removed; back to "Manual enrollment")
  discard:     draftKey
  progress:    accepted and ignored (the page is only rebuilt on publish, so it can't show a live progress screen)
  any op:      lang (required on the first run), [labels]: the page's language, as for library.py's op "page".
               Kept in ./selib-l10n.json (scratch), so later runs in this conversation reuse it; pass them again to change it.
Prints: artifact id, html path, and a one-line summary.
"""
import importlib.util, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
# The state model and draft helpers are shared with the database edition (library.py, beside this file).
# Loaded by path, since the script may run with -I (no script directory on sys.path).
_spec = importlib.util.spec_from_file_location("selib_library", HERE / "library.py")
_lib = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_lib)
ARTIFACT_ID, STATE_FILE, now_ms, slug, entry_from_props, load_args, page_labels, fill_labels = (
    _lib.ARTIFACT_ID, _lib.STATE_FILE, _lib.now_ms, _lib.slug, _lib.entry_from_props, _lib.load_args,
    _lib.page_labels, _lib.fill_labels)
L10N_FILE = pathlib.Path("selib-l10n.json")


def labels_for(a):
    """This run's labels: the ones passed now (saved for later runs), else the saved ones, else English."""
    if a.get("labels") or a.get("lang"):
        saved = json.loads(L10N_FILE.read_text()) if L10N_FILE.exists() else None
        if not a.get("labels") and saved and saved.get("lang") == a.get("lang"):
            return saved
        l10n = page_labels(a)
        L10N_FILE.write_text(json.dumps(l10n, ensure_ascii=False))
        return l10n
    if L10N_FILE.exists():
        return json.loads(L10N_FILE.read_text())
    sys.exit("pass lang on the first run in a conversation: the language the rep writes in (\"en\" for English). For any other "
             "language, also pass labels: every key of library-labels.json translated (see SKILL.md, \"Library language\")")


def main():
    a = load_args(sys.argv)
    op, tool = a.get("op"), a.get("tool")
    if not tool or "dispatch_readonly" not in tool:
        sys.exit("tool must be the fully qualified dispatch_readonly tool name")
    if op == "progress":
        print("progress skipped: nothing to publish")
        return
    l10n = labels_for(a)
    st = json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {}
    st.setdefault("v", 1); st.setdefault("unsaved", []); st.setdefault("removed", {}); st.setdefault("enrollRules", {})
    st["focus"] = None
    ts = now_ms()
    msg = "installed"
    if op == "propose":
        e = entry_from_props(a, st["unsaved"])
        st["unsaved"] = [x for x in st["unsaved"] if x["id"] != e["id"]] + [e]
        st["removed"].pop(e["id"], None)
        st["focus"] = {"key": "cad:" + e["id"], "at": ts}
        msg = f"proposed {e['n'] or e['id']} as Unsynced"
    elif op in ("saved", "discard"):
        if a.get("draftKey"):
            eid = "unsaved-" + slug(a["draftKey"])
            st["unsaved"] = [x for x in st["unsaved"] if x["id"] != eid]
            st["removed"][eid] = ts
        if op == "saved":
            st["refreshAfter"] = ts
            if a.get("cadenceId"):
                st["focus"] = {"key": "cad:" + a["cadenceId"], "at": ts}
                # what Salesforce must return before the page may show the saved cadence (not the browser's cached copy)
                steps = a.get("steps")
                st["pending"] = {"key": "cad:" + a["cadenceId"], "at": ts,
                                 "name": a.get("name") or a.get("draftKey") or "",
                                 "verb": "Saving changes to" if a.get("update") else "Creating",
                                 "steps": len(steps) if isinstance(steps, list) else steps, "lmAfter": a.get("lastModified")}
                if a.get("rule"):
                    st["enrollRules"][a["cadenceId"]] = {**a["rule"], "at": ts}
        msg = "saved" if op == "saved" else "discarded"
    elif op == "focus":
        st["focus"] = {"key": a["key"], "at": ts}
        if a.get("refresh"): st["refreshAfter"] = ts
        msg = "focus " + a["key"]
    elif op == "enroll-rule":
        st["enrollRules"][a["cadenceId"]] = {**a["rule"], "at": ts}
        st["refreshAfter"] = ts
        st["focus"] = {"key": "cad:" + a["cadenceId"], "at": ts}
        msg = "recorded entry rule"
    elif op == "clear-rule":
        st["enrollRules"][a["cadenceId"]] = {"entry": None, "via": None, "at": ts}
        msg = "cleared entry rule"
    elif op != "install":
        sys.exit(f"unknown op {op}")
    STATE_FILE.write_text(json.dumps(st))

    html = (HERE / "library-inline.html").read_text()
    assert html.count("__SELIB_STATE__") == 1 and html.count("__SELIB_TOOL__") == 1, "library.html placeholders missing"
    html = html.replace("__SELIB_TOOL__", tool).replace("__SELIB_STATE__", json.dumps(st, separators=(",", ":")).replace("</", "<\\/"))
    html = fill_labels(html, l10n)
    out = pathlib.Path(ARTIFACT_ID + ".artifact.html")
    out.write_text(html)
    print(ARTIFACT_ID, out.resolve(), msg, "language", l10n["lang"])
    _lib.reply_lang_note(l10n["lang"])


if __name__ == "__main__":
    main()
