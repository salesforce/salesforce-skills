#!/usr/bin/env python3
"""Sales Engagement Library, database edition.

Two outputs:
  op "page"  -> sales-engagement-library.html, ready to publish with the Artifact tool
                (connector call, save-sync and skeleton handling are already built in).
                Also writes selib-meta.json: the page's version, for the Library's "meta"
                collection (doc_id "version"), so a later conversation can tell whether the
                published page is older than this skill's library.html.
  op "check-version" -> compares the published version (an ArtifactData "list" of "meta")
                with library.html and prints "up to date" or "republish".
  any other op -> selib-event.json: ONE new document for the Library's "events" collection,
                holding only what changed. Write it with ArtifactData "set"
                (collection "events", doc_id = the printed id). No republish.

The page (library.html, beside this script) loads cadences, email templates and call
scripts from Salesforce by itself. The inline edition (library_inline.py, for sessions without ArtifactData) keeps its
state in the page itself and reuses this file's state helpers.

Usage:  python3 library.py selib-args.json     (a file holding the args JSON; preferred)
        python3 library.py '<json args>'
  op: page | check-version | propose | saved | focus | enroll-rule | clear-rule | discard | compact
  compact:     dir (the out_dir an ArtifactData "list" of "events" saved files into)
  check-version: dir (the out_dir an ArtifactData "list" of "meta" saved files into)
  server: the connector's display name (op "page" only), e.g. "Agentforce Sales"
  propose:     props (the cadence widgetProps), draftKey, ownerId, ownerName, [editsId, editsName, description, chatTitle]
  saved:       draftKey (if it was proposed), cadenceId, name, steps (int: main-track action step count,
               excluding Root), lastModified, [update true], [rule {entry, via}]
  focus:       key ("cad:<Id>" | "tpl:<Id>" | "cs:<Id>"), [refresh true]
  enroll-rule: cadenceId, rule {entry, via, [flowId]}   (flowId: the 301... Flow version Id; links "via" to Flow Builder)
  clear-rule:  cadenceId   (the auto-enroll automation was removed; back to "Manual enrollment")
  discard:     draftKey
  progress:    name, [verb], status | error | clear true
  find-draft:  dir (the out_dir an ArtifactData "list" of "events" saved files into), id ("unsaved-…" from the
               "Continue in chat" prompt). Writes selib-draft.json: the draft rebuilt as propose args
               (draftKey, description, owner, props with every step and any drafted template copy).
Prints: artifact id, html path, and a one-line summary.
"""
import json, pathlib, re, sys, time

ARTIFACT_ID = "sales-engagement-library"
HERE = pathlib.Path(__file__).resolve().parent
STATE_FILE = pathlib.Path("selib-state.json")
META_COL, META_DOC = "meta", "version"
KIND = {"email": "e", "autoEmail": "a", "call": "c", "task": "x", "cadenceLink": "x",
        "linkedInMail": "m", "linkedInConnection": "l", "screenFlow": "w", "copilot": "g"}


def load_args(argv):
    """The args JSON, from a file path (preferred: no shell quoting) or inline."""
    if len(argv) < 2:
        sys.exit("pass the args: a JSON file path (e.g. selib-args.json) or a JSON string")
    f = pathlib.Path(argv[1])
    if argv[1].endswith(".json") and f.is_file():
        return json.loads(f.read_text())
    return json.loads(argv[1])


def page_version(html=None):
    html = html if html is not None else (HERE / "library.html").read_text()
    m = re.search(r'<meta name="selib-version" content="([^"]+)"', html)
    return m.group(1) if m else None


def vkey(v):
    return tuple(int(x) if x.isdigit() else 0 for x in str(v).split("."))


def check_version(d):
    """Is the published Library's page older than this skill's library.html?"""
    have = None
    for f in sorted(d.rglob("*.json")) if d.is_dir() else []:
        x = json.loads(f.read_text())
        x = x.get("data") if isinstance(x.get("data"), dict) else x
        if x.get("selibVersion"):
            have = x["selibVersion"] if have is None or vkey(x["selibVersion"]) > vkey(have) else have
    want = page_version()
    if have and vkey(have) >= vkey(want):
        print("up to date", have)
    else:
        print("republish", have or "unversioned", "->", want)


def now_ms():
    return int(time.time() * 1000)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-") or "draft"


def minutes(timing):
    m = re.search(r"(\d{1,2}):(\d{2})\s*([AP]M)", timing or "", re.I)
    if not m:
        return None
    h, mm, ap = int(m.group(1)) % 12, int(m.group(2)), m.group(3).upper()
    return h * 60 + mm + (720 if ap == "PM" else 0)


def step(p, prev_day):
    day = p.get("day")
    day = int(day) if isinstance(day, (int, float)) or str(day).lstrip("-").isdigit() else prev_day
    tpl = p.get("template") or ""
    tag = "New" if tpl.startswith("[New]") else ("Existing" if tpl.startswith("[Existing]") else None)
    name = re.sub(r"^\[(New|Existing)\]\s*", "", tpl).split(" · ")[0].strip() or None
    kind = p.get("kind") or "email"
    out = {
        "t": p.get("step") or "Step",
        "k": KIND.get(kind, "x"),
        "label": (p.get("type") or {}).get("value"),
        "days": max(0, day - prev_day),
        "mins": minutes(p.get("timing")),
        "tpl": p.get("templateId"),
        "vars": None,
    }
    if name: out["tplName"] = name
    if tag: out["tplTag"] = tag
    if p.get("templateSubject"): out["tplSubject"] = p["templateSubject"]
    if p.get("templateBody"):
        if out["k"] in ("x", "l", "m"): out["note"] = p["templateBody"]
        else: out["tplBody"] = p["templateBody"]
    return out, day


def track(key, title, desc, steps):
    out, prev = [], 0
    for s in steps or []:
        st, prev = step(s, prev)
        out.append(st)
    return {"key": key, "title": title, "desc": desc or "", "steps": out}


def entry_from_props(a, existing):
    p = a["props"]
    eid = "unsaved-" + slug(a.get("draftKey") or p.get("cadenceTitle"))
    tracks = [track("main", "Main track", "", p.get("mainSteps"))]
    if p.get("positiveSteps"):
        tracks.append(track("Positive", "Positive track", p.get("positiveTrackDesc"), p["positiveSteps"]))
    if p.get("negativeSteps"):
        tracks.append(track("Negative", "Negative track", p.get("negativeTrackDesc"), p["negativeSteps"]))
    folder = (p.get("subtitle") or "").split(" · ")[0].strip() or "Not in Salesforce"
    ts = now_ms()
    prior = next((e for e in existing if e["id"] == eid), None)
    e = {
        "id": eid, "n": p.get("cadenceTitle") or "Untitled cadence", "d": a.get("description") or "",
        "f": folder, "exit": p.get("exitRule") or "No exit rules: runs until the last step",
        "tracks": tracks, "branchNote": p.get("branchNote") or "",
        "flags": {"title": p["flagsTitle"], "desc": p.get("flagsDesc") or ""} if p.get("flagsTitle") else None,
        "cd": prior["cd"] if prior else time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
        "lm": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
        "updatedAt": ts,
    }
    # who created the draft, so the page shows the real creator, not whoever is viewing
    owner_id = a.get("ownerId") or (prior or {}).get("o")
    owner_name = a.get("ownerName") or (prior or {}).get("on")
    if owner_id: e["o"] = owner_id
    if owner_name: e["on"] = owner_name
    if a.get("editsId"):
        e["editsId"] = a["editsId"]
        if a.get("editsName"): e["editsName"] = a["editsName"]
    if a.get("chatTitle"):
        e["chat"] = {"title": a["chatTitle"], "date": time.strftime("%Y-%m-%d")}
    return e


COMPACT_AT = 30      # compact once the Library holds more events than this
BATCH_MAX = 50       # ArtifactData batch limit (one entry is the snapshot)
TOMBSTONE_DAYS = 90  # drop removal markers older than this
DRAFT_DAYS = 60      # Unsynced drafts untouched this long are deleted (the page hides them from day 60 too)


BADGE = {"email": "info", "autoEmail": "warning", "call": "success", "linkedInMail": "info"}
LABEL = {"email": "Email", "autoEmail": "Auto-send email", "call": "Call", "task": "Task", "cadenceLink": "Cadence Link",
         "linkedInMail": "LinkedIn InMail", "linkedInConnection": "LinkedIn Connection Request", "screenFlow": "Screen Flow"}


def fmt_time(mins):
    if mins is None:
        return None
    h, m = divmod(int(mins), 60)
    return "%d:%02d %s" % ((h % 12) or 12, m, "PM" if h >= 12 else "AM")


def props_steps(steps):
    """The page's compact steps -> the propose props shape (inverse of step())."""
    out, day = [], 0
    for i, st in enumerate(steps or []):
        day += st.get("days") or 0
        kind = next((k for k, v in KIND.items() if v == st.get("k")), "email")
        if st.get("k") == "x":
            kind = "cadenceLink" if st.get("label") == "Cadence Link" else "task"
        label = st.get("label") or LABEL.get(kind, "Task")
        t = fmt_time(st.get("mins"))
        row = {"order": str(i + 1), "step": st.get("t") or "Step",
               "type": {"value": label, "badgeVariant": BADGE.get(kind, "neutral")},
               "timing": ("Day %d, %s" % (day, t)) if t else "Day %d" % day, "day": day, "kind": kind,
               "template": ("[%s] %s" % (st["tplTag"], st.get("tplName") or "")).strip() if st.get("tplTag") else (st.get("tplName") or "")}
        if st.get("tpl"): row["templateId"] = st["tpl"]
        if st.get("tplSubject"): row["templateSubject"] = st["tplSubject"]
        if st.get("tplBody") or st.get("note"): row["templateBody"] = st.get("tplBody") or st.get("note")
        out.append(row)
    return out


def find_draft(d, want):
    """Latest copy of one Unsynced draft from a downloaded events folder, as propose args."""
    best, gone = None, 0
    for f in sorted(d.rglob("*.json")):
        x = json.loads(f.read_text())
        x = x.get("data") if isinstance(x.get("data"), dict) else x
        gone = max(gone, (x.get("removed") or {}).get(want, 0))
        for u in x.get("unsaved") or []:
            if u.get("id") == want and (not best or (u.get("updatedAt") or 0) >= (best.get("updatedAt") or 0)):
                best = u
    if not best or (best.get("updatedAt") or 0) <= gone:
        sys.exit("draft %s not found (it was saved, deleted, or expired after 60 days)" % want)
    tr = {t.get("key"): t for t in best.get("tracks") or []}
    main = tr.get("main") or {"steps": []}
    props = {"cadenceTitle": best.get("n"), "stateLabel": "PROPOSED",
             "subtitle": "%s · %d steps" % (best.get("f") or "My Cadences (private)", len(main["steps"])),
             "exitRule": best.get("exit"), "mainTrackTitle": "Main track · %d steps" % len(main["steps"]),
             "mainSteps": props_steps(main["steps"])}
    for key in ("Positive", "Negative"):
        t = tr.get(key)
        if t and t.get("steps"):
            k = key.lower()
            props[k + "TrackTitle"] = "%s track · %d steps" % (key, len(t["steps"]))
            if t.get("desc"): props[k + "TrackDesc"] = t["desc"]
            props[k + "Steps"] = props_steps(t["steps"])
    if best.get("branchNote"): props["branchNote"] = best["branchNote"]
    if best.get("flags"):
        props["flagsTitle"] = best["flags"].get("title")
        if best["flags"].get("desc"): props["flagsDesc"] = best["flags"]["desc"]
    args = {"op": "propose", "draftKey": want[len("unsaved-"):] if want.startswith("unsaved-") else want,
            "description": best.get("d") or "", "props": props}
    for a, b in (("o", "ownerId"), ("on", "ownerName"), ("editsId", "editsId"), ("editsName", "editsName")):
        if best.get(a): args[b] = best[a]
    out = pathlib.Path("selib-draft.json"); out.write_text(json.dumps(args, indent=1))
    print("draft", want, out.resolve(), "%s · %d main-track steps" % (best.get("n"), len(main["steps"])))


def compact(d):
    """Fold every event into one snapshot event and list the oldest ones to delete."""
    files = sorted(d.rglob("*.json"))
    evs = []
    for f in files:
        x = json.loads(f.read_text())
        data = x.get("data") if isinstance(x.get("data"), dict) else x
        evs.append({"id": x.get("id") or f.stem, "version": x.get("version"), "data": data})
    if len(evs) <= COMPACT_AT:
        print("nothing to compact", len(evs), "events")
        return
    evs.sort(key=lambda e: e["data"].get("at") or 0)
    entries, removed, rules, snap = {}, {}, {}, {}
    for e in evs:
        x = e["data"]
        for rid, ts in (x.get("removed") or {}).items():
            removed[rid] = max(ts, removed.get(rid, 0))
        for u in x.get("unsaved") or []:
            cur = entries.get(u["id"])
            if not cur or (u.get("updatedAt") or 0) >= (cur.get("updatedAt") or 0):
                entries[u["id"]] = u
        for cid, r in (x.get("enrollRules") or {}).items():
            if not rules.get(cid) or (r.get("at") or 0) >= (rules[cid].get("at") or 0):
                rules[cid] = r
        for k in ("focus", "pending", "refreshCadence"):
            if x.get(k) and (not snap.get(k) or x[k].get("at", 0) >= snap[k].get("at", 0)):
                snap[k] = x[k]
        if x.get("refreshAfter"):
            snap["refreshAfter"] = max(x["refreshAfter"], snap.get("refreshAfter", 0))
    draft_cutoff = now_ms() - DRAFT_DAYS * 86400e3
    entries = {k: v for k, v in entries.items() if (v.get("updatedAt") or 0) > removed.get(k, 0) and (v.get("updatedAt") or 0) >= draft_cutoff}
    cutoff = now_ms() - TOMBSTONE_DAYS * 86400e3
    removed = {k: v for k, v in removed.items() if v >= cutoff or k in entries}
    rules = {k: v for k, v in rules.items() if v.get("entry")}
    last = max(e["data"].get("at") or 0 for e in evs)
    snap.update(at=last, compacted=len(evs), unsaved=list(entries.values()), removed=removed, enrollRules=rules)
    out = pathlib.Path("selib-snapshot.json"); out.write_text(json.dumps(snap))
    doc_id = "e%d-snapshot" % last
    writes = [{"op": "set", "collection": "events", "doc_id": doc_id, "file_path": str(out.resolve())}]
    for e in evs[:BATCH_MAX - 1]:
        if e["id"] == doc_id:
            continue
        w = {"op": "delete", "collection": "events", "doc_id": e["id"]}
        if e["version"] is not None:
            w["if_version"] = e["version"]
        writes.append(w)
    pathlib.Path("selib-compact-writes.json").write_text(json.dumps(writes))
    print("compact", len(evs), "events ->", "1 snapshot +", len(writes) - 1, "deletes; writes in", pathlib.Path("selib-compact-writes.json").resolve())


def main():
    a = load_args(sys.argv)
    op = a.get("op")
    if op == "check-version":
        check_version(pathlib.Path(a.get("dir") or "selib-meta"))
        return
    if op == "compact":
        compact(pathlib.Path(a["dir"]))
        return
    if op == "find-draft":
        find_draft(pathlib.Path(a["dir"]), a["id"])
        return
    if op == "page":
        server = a.get("server")
        if not server or server.startswith("mcp__"):
            sys.exit("server must be the connector's display name, e.g. \"Agentforce Sales\"")
        html = (HERE / "library.html").read_text()
        assert html.count("__SELIB_STATE__") == 1 and html.count("__SELIB_SERVER__") == 1, "library.html placeholders missing"
        html = html.replace("__SELIB_SERVER__", server.replace('"', '\\"')).replace("__SELIB_STATE__", '{"v":1}')
        out = pathlib.Path(ARTIFACT_ID + ".html"); out.write_text(html)
        print(ARTIFACT_ID, out.resolve(), "page built")
        meta = pathlib.Path("selib-meta.json"); meta.write_text(json.dumps({"selibVersion": page_version(html), "at": now_ms()}))
        print("meta", META_COL, META_DOC, meta.resolve(), "version", page_version(html))
        return
    st = json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {}
    st.setdefault("v", 1); st.setdefault("unsaved", []); st.setdefault("removed", {}); st.setdefault("enrollRules", {})
    st["focus"] = None
    ts = now_ms()
    ev = {"at": ts}
    msg = "installed"
    if op == "propose":
        e = entry_from_props(a, st["unsaved"])
        st["unsaved"] = [x for x in st["unsaved"] if x["id"] != e["id"]] + [e]
        st["removed"].pop(e["id"], None)
        st["focus"] = {"key": "cad:" + e["id"], "at": ts}
        ev.update(unsaved=[e], focus=st["focus"])
        msg = f"proposed {e['n']} as Unsynced"
    elif op in ("saved", "discard"):
        if a.get("draftKey"):
            eid = "unsaved-" + slug(a["draftKey"])
            st["unsaved"] = [x for x in st["unsaved"] if x["id"] != eid]
            st["removed"][eid] = ts
            ev["removed"] = {eid: ts}
        if op == "saved":
            steps = a.get("steps")
            if isinstance(steps, list):
                steps = len(steps)  # a read-back step list was passed: the page needs the count
            if steps is not None and (isinstance(steps, bool) or not isinstance(steps, int) or steps < 0):
                raise SystemExit("saved: steps must be the number of main-track action steps (a whole number), got " + repr(a.get("steps")))
            if not a.get("cadenceId"):
                st["refreshAfter"] = ts
                ev["refreshAfter"] = ts
            if a.get("cadenceId"):
                st["focus"] = {"key": "cad:" + a["cadenceId"], "at": ts}
                ev["focus"] = st["focus"]
                ev["pending"] = {"key": "cad:" + a["cadenceId"], "at": ts,
                                 "name": a.get("name") or a.get("draftKey") or "your cadence",
                                 "verb": "Saving changes to" if a.get("update") else "Creating",
                                 "steps": steps, "lmAfter": a.get("lastModified")}
                if a.get("rule"):
                    st["enrollRules"][a["cadenceId"]] = {**a["rule"], "at": ts}
                    ev["enrollRules"] = {a["cadenceId"]: st["enrollRules"][a["cadenceId"]]}
        if op == "discard":
            ev["progress"] = {"at": ts, "clear": True}
        msg = "saved" if op == "saved" else "discarded"
    elif op == "progress":
        # what the chat is doing right now, shown as the page's progress screen until the "saved" event arrives
        if not (a.get("status") or a.get("error") or a.get("clear")):
            sys.exit("progress: pass status (e.g. \"Creating 2 email templates…\"), error, or clear: true")
        ev["progress"] = {"at": ts, "name": a.get("name") or a.get("draftKey") or "your cadence",
                          "verb": a.get("verb") or "Creating", "status": a.get("status"),
                          "error": a.get("error"), "clear": bool(a.get("clear"))}
        msg = "progress " + (a.get("status") or a.get("error") or "cleared")
    elif op == "focus":
        st["focus"] = {"key": a["key"], "at": ts}
        ev["focus"] = st["focus"]
        if a.get("refresh"):
            if str(a["key"]).startswith("cad:"):
                ev["refreshCadence"] = {"id": a["key"][4:], "at": ts}  # one cadence changed: re-read just it
            else:
                st["refreshAfter"] = ts; ev["refreshAfter"] = ts    # a new template or script: normal refresh
        ev["progress"] = {"at": ts, "clear": True}
        msg = "focus " + a["key"]
    elif op == "enroll-rule":
        st["enrollRules"][a["cadenceId"]] = {**a["rule"], "at": ts}
        st["focus"] = {"key": "cad:" + a["cadenceId"], "at": ts}
        ev.update(enrollRules={a["cadenceId"]: st["enrollRules"][a["cadenceId"]]}, refreshCadence={"id": a["cadenceId"], "at": ts}, focus=st["focus"])
        msg = "recorded entry rule"
    elif op == "clear-rule":
        st["enrollRules"][a["cadenceId"]] = {"entry": None, "via": None, "at": ts}
        ev["enrollRules"] = {a["cadenceId"]: st["enrollRules"][a["cadenceId"]]}
        msg = "cleared entry rule"
    else:
        sys.exit(f"unknown op {op}")
    STATE_FILE.write_text(json.dumps(st))
    out = pathlib.Path("selib-event.json"); out.write_text(json.dumps(ev))
    print("event", "e%d-%s" % (ts, slug(op)), out.resolve(), msg)


if __name__ == "__main__":
    main()