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
  check-version: dir (the out_dir an ArtifactData "list" of "meta" saved files into), [lang]
               (with lang, a page published in another language also prints "republish")
  server: the connector's display name (op "page" only), e.g. "Agentforce Sales", or host:<NAME> for a
          local MCP server, e.g. "host:salesforce-mcp"; [changeServer true] only when the rep's connector changed
  page:        server, [changeServer, lang, labels]: the page's language. lang is a BCP 47 tag ("es", "pt-BR");
               labels is a path to a JSON file (or an object) mapping the keys of library-labels.json
               to their translations, placeholders like {name} kept; a key left out keeps its English
               text and is named in a note on stderr. English: omit both.
  propose:     props (the cadence widgetProps), draftKey, ownerId, ownerName, [editsId, editsName, description, chatTitle]
  saved:       draftKey (if it was proposed), cadenceId, name, steps (int: main-track action step count,
               excluding Root), lastModified, [update true], [rule {entry, via}]
  focus:       key ("cad:<Id>" | "tpl:<Id>" | "cs:<Id>"), [refresh true]
  enroll-rule: cadenceId, rule {entry, via, [flowId]}   (flowId: the 301... Flow version Id; links "via" to Flow Builder)
  clear-rule:  cadenceId   (the auto-enroll automation was removed; back to "Manual enrollment")
  discard:     draftKey
  progress:    name, [verb], status | error | clear true
  find-draft:  dir (the out_dir an ArtifactData "list" of "events" saved files into), id ("unsaved-…" from the
               "Continue in chat" prompt), [lang, labels] (as for page: words the rebuilt props). Writes selib-draft.json: the draft rebuilt as propose args
               (draftKey, description, owner, props with every step and any drafted template copy).
Prints: artifact id, html path, and a one-line summary.
"""
import json, pathlib, re, sys, time

ARTIFACT_ID = "sales-engagement-library"
HERE = pathlib.Path(__file__).resolve().parent
STATE_FILE = pathlib.Path("selib-state.json")
LABELS_FILE = HERE / "references" / "library-labels.json"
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


PLACEHOLDER = re.compile(r"\{(\w+)\}")
PLURAL_FORMS = ("_zero", "_one", "_two", "_few", "_many", "_other")
LANG_TAG = re.compile(r"[A-Za-z]{2,3}([-_][A-Za-z0-9]{2,8})*")


def english(lang):
    return not lang or re.match(r"en([-_]|$)", lang, re.I) is not None


def norm_lang(lang):
    """The language without its region: a page written for "es" serves "es_ES" and "es-MX" too."""
    return re.split(r"[-_]", lang or "en")[0].lower()


def page_labels(a):
    """The page's language and labels: library-labels.json (English) merged with the skill's translations.

    labels (a path to a JSON file, or an object) maps keys of library-labels.json to translated text; it may
    also be {"lang": ..., "labels": {...}}. A key left out keeps its English default; for a language other than
    English, a note on stderr names those keys. Returns {"lang", "labels"}; exits with every problem listed."""
    en = json.loads(LABELS_FILE.read_text())
    lang, raw = a.get("lang"), a.get("labels")
    errs = []
    if isinstance(raw, str):
        try:
            raw = json.loads(pathlib.Path(raw).read_text())
        except (OSError, ValueError) as e:
            sys.exit(f"labels: can't read {a['labels']}: {e}")
    if isinstance(raw, dict) and isinstance(raw.get("labels"), dict):
        lang = lang or raw.get("lang")
        raw = raw["labels"]
    raw = raw or {}
    if not isinstance(raw, dict):
        sys.exit("labels must be a JSON object of key -> text")
    if lang is not None and (not isinstance(lang, str) or not LANG_TAG.fullmatch(lang)):
        sys.exit(f"lang must be a language tag like \"es\" or \"pt-BR\", not {lang!r}")
    if raw and not lang:
        errs.append("labels need lang (the language they are written in)")
    for k, v in raw.items():
        form = next((f for f in PLURAL_FORMS if k.endswith(f) and k[:-len(f)] + "_other" in en), None)
        ref = en.get(k) or (en[k[:-len(form)] + "_other"] if form else None)
        if ref is None:
            errs.append(f"unknown key {k}")
            continue
        if not isinstance(v, str) or not v.strip():
            errs.append(f"{k}: must be non-blank text")
            continue
        want, got = set(PLACEHOLDER.findall(ref)), set(PLACEHOLDER.findall(v))
        if got - want:
            errs.append(f"{k}: unknown placeholder(s) " + ", ".join("{%s}" % x for x in sorted(got - want)))
        missing = want - got - ({"n"} if form else set())  # a plural form may spell out its number ("one step")
        if missing:
            errs.append(f"{k}: keep the placeholder(s) " + ", ".join("{%s}" % x for x in sorted(missing)))
    if errs:
        sys.exit("labels rejected:\n  " + "\n  ".join(errs))
    if not english(lang):  # a key left out shows its English default; say which, so they can be translated
        missing = [k for k in en if k not in raw and not any(k.endswith(f) for f in PLURAL_FORMS if f != "_other")]
        if missing:
            print(f"note: {len(missing)} key(s) not translated for {lang}, shown in English: " + ", ".join(missing[:25])
                  + (", …" if len(missing) > 25 else ""), file=sys.stderr)
    return {"lang": lang or "en", "labels": {**en, **raw}}


def fill_labels(html, l10n):
    """Writes the labels into the page's label block (the JSON can't close the script tag)."""
    assert html.count("__SELIB_LABELS__") == 1, "library page labels placeholder missing"
    return html.replace("__SELIB_LABELS__", json.dumps(l10n, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"))


def plural_category(lang, n):
    """CLDR cardinal category of a whole number n, as the page's Intl.PluralRules gives it (counts only)."""
    base = re.split(r"[-_]", str(lang or "en"))[0].lower()
    m10, m100 = n % 10, n % 100
    if base in ("ja", "zh", "ko", "vi", "th", "id", "ms", "lo", "my", "km", "yo"):
        return "other"
    if base in ("ru", "uk", "be"):
        return "one" if m10 == 1 and m100 != 11 else "few" if 2 <= m10 <= 4 and not 12 <= m100 <= 14 else "many"
    if base in ("hr", "sr", "bs"):
        return "one" if m10 == 1 and m100 != 11 else "few" if 2 <= m10 <= 4 and not 12 <= m100 <= 14 else "other"
    if base == "pl":
        return "one" if n == 1 else "few" if 2 <= m10 <= 4 and not 12 <= m100 <= 14 else "many"
    if base in ("cs", "sk"):
        return "one" if n == 1 else "few" if 2 <= n <= 4 else "other"
    if base == "lt":
        return "one" if m10 == 1 and not 11 <= m100 <= 19 else "few" if m10 >= 2 and not 11 <= m100 <= 19 else "other"
    if base == "lv":
        return "zero" if m10 == 0 or 11 <= m100 <= 19 else "one" if m10 == 1 and m100 != 11 else "other"
    if base == "ro":
        return "one" if n == 1 else "few" if n == 0 or 1 <= m100 <= 19 else "other"
    if base == "sl":
        return {1: "one", 2: "two", 3: "few", 4: "few"}.get(m100, "other")
    if base == "ar":
        return {0: "zero", 1: "one", 2: "two"}.get(n) or ("few" if 3 <= m100 <= 10 else "many" if 11 <= m100 <= 99 else "other")
    if base == "he":
        return {1: "one", 2: "two"}.get(n, "other")
    if base == "ga":
        return {1: "one", 2: "two"}.get(n) or ("few" if 3 <= n <= 6 else "many" if 7 <= n <= 10 else "other")
    if base == "cy":
        return {0: "zero", 1: "one", 2: "two", 3: "few", 6: "many"}.get(n, "other")
    if base in ("is", "mk"):
        return "one" if m10 == 1 and m100 != 11 else "other"
    if base in ("hi", "bn", "fa", "gu", "kn", "zu", "am", "as"):
        return "one" if n in (0, 1) else "other"
    many = n != 0 and n % 1000000 == 0
    if base == "fr" or (base == "pt" and str(lang).lower().replace("_", "-") != "pt-pt"):
        return "one" if n in (0, 1) else "many" if many else "other"
    if base in ("es", "it", "ca", "pt"):
        return "one" if n == 1 else "many" if many else "other"
    return "one" if n == 1 else "other"


def lab(l10n, key, count=None, **v):
    """One label as text, for the props find-draft rebuilds (plural: the page's CLDR category, else _other)."""
    L = l10n["labels"]
    if count is not None:
        c = key + "_" + plural_category(l10n.get("lang"), count)
        key = c if isinstance(L.get(c), str) and L[c].strip() else key + "_other"
        v["n"] = count
    return PLACEHOLDER.sub(lambda m: str(v[m.group(1)]) if m.group(1) in v else m.group(0), L[key])


def page_version(html=None):
    html = html if html is not None else (HERE / "library.html").read_text()
    m = re.search(r'<meta name="selib-version" content="([^"]+)"', html)
    return m.group(1) if m else None


def vkey(v):
    return tuple(int(x) if x.isdigit() else 0 for x in str(v).split("."))


def check_version(d, lang=None):  # main() always passes lang; None (tests, old callers) skips the language check
    """Is the published Library's page older than this skill's library.html, or (with lang) in another language?"""
    have, have_lang, have_server, at = None, None, None, -1
    for f in sorted(d.rglob("*.json")) if d.is_dir() else []:
        x = json.loads(f.read_text())
        x = x.get("data") if isinstance(x.get("data"), dict) else x
        if x.get("selibVersion"):
            have = x["selibVersion"] if have is None or vkey(x["selibVersion"]) > vkey(have) else have
            if (x.get("at") or 0) >= at:
                at, have_lang, have_server = x.get("at") or 0, x.get("lang") or "en", x.get("server")
    remember_server(have_server)
    if have_server:
        print("server", have_server, "(the connector name the published page uses: pass it to op page)")
    want = page_version()
    if have and vkey(have) >= vkey(want) and (lang is None or norm_lang(have_lang) == norm_lang(lang)):
        print("up to date", have)
        return False
    elif have and vkey(have) >= vkey(want):
        print("republish", have, "->", want, "language", have_lang, "->", lang)
    else:
        print("republish", have or "unversioned", "->", want)
    return True


REPLY_LANG_FILE = pathlib.Path("selib-reply-lang.json")  # scratch: the rep's language, from check-version / page
SERVER_FILE = pathlib.Path("selib-server.json")  # scratch: the connector name the published page uses, from check-version / page


def remember_server(server):
    if server:
        SERVER_FILE.write_text(json.dumps({"server": server}))
    elif SERVER_FILE.exists():
        SERVER_FILE.unlink()


def remember_reply_lang(lang, republish=False):
    REPLY_LANG_FILE.write_text(json.dumps({"lang": lang, "republish": republish}))


def republish_pending(a):
    """check-version said republish and no page was built since: the event would land on the old page."""
    if a.get("pageFailed") or not REPLY_LANG_FILE.exists():
        return
    x = json.loads(REPLY_LANG_FILE.read_text())
    if x.get("republish"):
        sys.exit(f"republish first: check-version said republish, but the page hasn't been built. Run op page (lang {x.get('lang')}"
                 + ("" if english(x.get("lang")) else ", with labels") + "), publish it and record the version "
                 "(SKILL.md, \"Publish the page\"), then run this event again. Only if that publish failed, "
                 "add \"pageFailed\": true to this event.")


def reply_lang_note(lang=None):
    """A reminder printed last, right before the model writes its reply: the Library's language is the chat's too."""
    if lang is None and REPLY_LANG_FILE.exists():
        lang = json.loads(REPLY_LANG_FILE.read_text()).get("lang")
    if lang and not english(lang):
        print(f"reply in {lang}: write your whole reply to the rep in {lang}, the language you gave the Library, "
              "even where this skill quotes the line in English or the org's names are in English")


def now_ms():
    return int(time.time() * 1000)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-") or "draft"


# 12-hour markers written before the time (午後3:00, 오후 3:00) or after it (3:00 PM, 3:00 p. m., ٣:٠٠ م)
PM_BEFORE, AM_BEFORE = ("午後", "下午", "오후"), ("午前", "上午", "오전")
TIME = re.compile(r"(?<![\d.,])(\d{1,2})[:h](\d{2})(?!\d|[.,]\d)"  # not "2.10": a decimal or a step number isn't a time; "14:30." still is
                  r"(?:\s*(?:([ap])\.?\s?m\b\.?|([صم])(?!\w)))?", re.I)


def minutes(timing):
    """Start time in minutes after midnight, read from the step's timing text: "9:00 AM", "9:00 a. m.", "14:30",
    "14h30", "午後3:00", "오후 3:00", "٣:٠٠ م". Only a fallback: props carry the time as a number in "minutes"."""
    text = timing or ""
    m = TIME.search(text)
    if not m:
        return None
    h, mm = int(m.group(1)), int(m.group(2))
    if h > 23 or mm > 59:
        return None
    before = text[:m.start()].rstrip()
    pm = (m.group(3) or "").lower() == "p" or m.group(4) == "م" or before.endswith(PM_BEFORE)
    am = (m.group(3) or "").lower() == "a" or m.group(4) == "ص" or before.endswith(AM_BEFORE)
    if (pm or am) and 1 <= h <= 12:
        h = h % 12 + (12 if pm else 0)
    return h * 60 + mm


def start_minutes(p):
    """The step's start time: the "minutes" prop (scheduledStartTimeInMinutes) when given, else read from "timing"."""
    v = p.get("minutes")
    if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v < 1440:
        return int(v)
    return minutes(p.get("timing"))


def step(p, prev_day):
    day = p.get("day")
    day = int(day) if isinstance(day, (int, float)) or str(day).lstrip("-").isdigit() else prev_day
    tpl = p.get("template") or ""
    tag = "New" if tpl.startswith("[New]") else ("Existing" if tpl.startswith("[Existing]") else None)
    name = re.sub(r"^\[(New|Existing)\]\s*", "", tpl).split(" · ")[0].strip() or None
    kind = p.get("kind") or "email"
    out = {
        "t": p.get("step") or "",
        "k": KIND.get(kind, "x"),
        "label": (p.get("type") or {}).get("value"),
        "days": max(0, day - prev_day),
        "mins": start_minutes(p),
        "tpl": p.get("templateId"),
        "vars": None,
    }
    if kind == "cadenceLink": out["link"] = True  # the type label is in the rep's language, so it can't mark the link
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
    # name: what the page words the track title from, in its own language ("" is the main track)
    return {"key": key, "name": "" if key == "main" else key, "title": title, "desc": desc or "", "steps": out}


def entry_from_props(a, existing):
    p = a["props"]
    eid = "unsaved-" + slug(a.get("draftKey") or p.get("cadenceTitle"))
    tracks = [track("main", "Main track", "", p.get("mainSteps"))]
    if p.get("positiveSteps"):
        tracks.append(track("Positive", "Positive track", p.get("positiveTrackDesc"), p["positiveSteps"]))
    if p.get("negativeSteps"):
        tracks.append(track("Negative", "Negative track", p.get("negativeTrackDesc"), p["negativeSteps"]))
    sub = (p.get("subtitle") or "").split(" · ")
    folder = sub[0].strip() if len(sub) > 1 else ""  # "folder · N steps"; none: the page words the folder in its language
    ts = now_ms()
    prior = next((e for e in existing if e["id"] == eid), None)
    e = {
        "id": eid, "n": p.get("cadenceTitle") or "", "d": a.get("description") or "",
        "f": folder, "exit": p.get("exitRule") or "",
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


KIND_LABEL = {"email": "kindEmail", "autoEmail": "kindAutoEmail", "call": "kindCall", "task": "kindTask",
              "cadenceLink": "kindCadenceLink", "linkedInMail": "kindLinkedInMail",
              "linkedInConnection": "kindLinkedInConnection", "screenFlow": "kindScreenFlow", "copilot": "kindAgentforce"}


def fmt_time(mins, clock=12):
    if mins is None:
        return None
    h, m = divmod(int(mins), 60)
    if clock == 24:
        return "%d:%02d" % (h, m)
    return "%d:%02d %s" % ((h % 12) or 12, m, "PM" if h >= 12 else "AM")


def props_steps(steps, l10n=None):
    """The page's compact steps -> the propose props shape (inverse of step())."""
    out, day = [], 0
    for i, st in enumerate(steps or []):
        day += st.get("days") or 0
        kind = next((k for k, v in KIND.items() if v == st.get("k")), "email")
        if st.get("k") == "x":
            kind = "cadenceLink" if st.get("link") or st.get("label") == "Cadence Link" else "task"
        if l10n:  # a translated Library: the rebuilt props are in its language
            label = st.get("label") or lab(l10n, KIND_LABEL.get(kind, "kindTask"))
            t = fmt_time(st.get("mins"), 24)
            timing = lab(l10n, "dayTime", n=day, time=t) if t else lab(l10n, "dayN", n=day)
        else:
            label = st.get("label") or LABEL.get(kind, "Task")
            t = fmt_time(st.get("mins"))
            timing = ("Day %d, %s" % (day, t)) if t else "Day %d" % day
        row = {"order": str(i + 1), "step": st.get("t") or "",
               "type": {"value": label, "badgeVariant": BADGE.get(kind, "neutral")},
               "timing": timing, "day": day, "kind": kind,
               **({"minutes": st["mins"]} if isinstance(st.get("mins"), int) else {}),
               "template": ("[%s] %s" % (st["tplTag"], st.get("tplName") or "")).strip() if st.get("tplTag") else (st.get("tplName") or "")}
        if st.get("tpl"): row["templateId"] = st["tpl"]
        if st.get("tplSubject"): row["templateSubject"] = st["tplSubject"]
        if st.get("tplBody") or st.get("note"): row["templateBody"] = st.get("tplBody") or st.get("note")
        out.append(row)
    return out


def find_draft(d, want, l10n=None):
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
    L = l10n if l10n and not english(l10n["lang"]) else None
    nsteps = lambda n: lab(L, "steps", count=n) if L else "%d steps" % n
    folder = best.get("f") if best.get("f") not in (None, "", "Not in Salesforce") else None  # the page words a missing folder
    props = {"cadenceTitle": best.get("n"), "stateLabel": "PROPOSED",
             "subtitle": "%s · %s" % (folder, nsteps(len(main["steps"]))) if folder else nsteps(len(main["steps"])),
             "exitRule": best.get("exit"),
             "mainTrackTitle": "%s · %s" % (lab(L, "trackMain") if L else "Main track", nsteps(len(main["steps"]))),
             "mainSteps": props_steps(main["steps"], L)}
    for key in ("Positive", "Negative"):
        t = tr.get(key)
        if t and t.get("steps"):
            k = key.lower()
            props[k + "TrackTitle"] = "%s · %s" % (lab(L, "track" + key) if L else key + " track", nsteps(len(t["steps"])))
            if t.get("desc"): props[k + "TrackDesc"] = t["desc"]
            props[k + "Steps"] = props_steps(t["steps"], L)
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
    if op in ("check-version", "page") and not a.get("lang"):
        sys.exit(op + ": pass lang, the language the rep writes in (\"en\" for English). For any other language, also pass labels: "
                 "every key of library-labels.json translated (see SKILL.md, \"Library language\")")
    if op == "check-version":
        remember_reply_lang(a["lang"], check_version(pathlib.Path(a.get("dir") or "selib-meta"), a.get("lang")))
        reply_lang_note(a["lang"])  # notes between the calls that follow are for the rep too
        return
    if op == "compact":
        compact(pathlib.Path(a["dir"]))
        return
    if op == "find-draft":
        find_draft(pathlib.Path(a["dir"]), a["id"], page_labels(a) if a.get("labels") or a.get("lang") else None)
        return
    if op == "page":
        server = a.get("server")
        if not server or server.startswith("mcp__"):
            sys.exit("server must be the connector's display name, e.g. \"Agentforce Sales\", "
                     "or host:<NAME> for a local MCP server, e.g. \"host:salesforce-mcp\"")
        known = json.loads(SERVER_FILE.read_text()).get("server") if SERVER_FILE.exists() else None
        if known and server != known and not a.get("changeServer"):
            sys.exit("server: the published Library calls \"%s\", and its stored permission names that connector. Pass \"server\": \"%s\". "
                     "Only if the rep's Salesforce connector itself changed, pass \"changeServer\": true and publish with the full capabilities." % (known, known))
        l10n = page_labels(a)
        html = (HERE / "library.html").read_text()
        assert html.count("__SELIB_STATE__") == 1 and html.count("__SELIB_SERVER__") == 1, "library.html placeholders missing"
        html = html.replace("__SELIB_SERVER__", server.replace('"', '\\"')).replace("__SELIB_STATE__", '{"v":1}')
        html = fill_labels(html, l10n)
        out = pathlib.Path(ARTIFACT_ID + ".html"); out.write_text(html)
        print(ARTIFACT_ID, out.resolve(), "page built", "language", l10n["lang"])
        remember_reply_lang(l10n["lang"])
        remember_server(server)
        meta = pathlib.Path("selib-meta.json"); meta.write_text(json.dumps({"selibVersion": page_version(html), "lang": l10n["lang"], "server": server, "at": now_ms()}))
        print("meta", META_COL, META_DOC, meta.resolve(), "version", page_version(html))
        return
    republish_pending(a)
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
        msg = f"proposed {e['n'] or e['id']} as Unsynced"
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
                                 "name": a.get("name") or a.get("draftKey") or "",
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
        ev["progress"] = {"at": ts, "name": a.get("name") or a.get("draftKey") or "",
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
    reply_lang_note()


if __name__ == "__main__":
    main()
