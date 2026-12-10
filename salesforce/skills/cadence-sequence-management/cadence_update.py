#!/usr/bin/env python3
"""Update-safety helper for the cadence-sequence-management skill.

Usage:
  python3 cadence_update.py build-raw cadence.json steps.json rules.json [variants*.json ...] > base_body.json
  python3 cadence_update.py build-raw cadence.json rules.json > base_body.json   (cadence.json holds the
      cadence-plus-steps read, with the steps nested under ActionCadenceSteps; the small-edit fast path)
  python3 cadence_update.py apply  base_body.json changes.json     (writes new_body.json + approved.json, then checks)
  python3 cadence_update.py build  current.json              > base_body.json   (older combined form)
  python3 cadence_update.py check  base_body.json new_body.json approved.json

build-raw takes each query's dispatch_readonly response pasted verbatim into its own file
(the whole {"status_code", "body": {"records": [...]}} envelope, or just the records array),
so nothing has to be restructured by hand.

apply takes a small change spec and does the edit, the approved list and the check in one go:
  {"cadence": {"description": "...", "name": "..."},
   "steps": {"<stepId>": {"day": 7, "stepTitle": "...", "stepAttributes.templateId": "..."}}}
"day" is the step's absolute day (Day N, as the rep sees it). Other steps keep their own
absolute day, so the gaps the API stores are recomputed for the whole track and every
gap that changes is listed. Inserting, removing, or retyping steps is still done by hand
(see references/update.md).

`build` maps a raw read of the existing cadence (current.json, written by the
agent from the Step 1 SOQL queries in references/update.md) into the PUT body
shape, and prints anything it couldn't map to stderr as "AT RISK" (missing
timing pair, defaulted) or "BLOCK" (HasVariant=true with no variants read).
It refuses (exit 1, "BLOCKED:") when a step row is missing a queried column or
the response's "attributes" - the sign the rows were retyped, not copied.

`check` diffs base_body.json (before) against new_body.json (the agent's
edited copy) and fails unless every difference is listed in approved.json -
the user-approved change set. Exits 0 and prints "OK" only when every diff
was approved; otherwise exits 1 and lists each unapproved diff.
"""
import json
import sys

ATTR = {
    "ScheduledDaysUntilStart": "scheduledDaysUntilStart",
    "ScheduledStartTimeInMinutes": "scheduledStartTimeInMinutes",
    "ScheduledStartDelayInMinutes": "scheduledStartDelayInMinutes",
    "TemplateId": "templateId",
    "StepComments": "stepComments",
    "ChainedCadenceId": "chainedCadenceId",
    "ScreenFlowReference": "screenFlowReference",
    "IsThreaded": "isThreaded",
    "ScheduledDaysUntilDue": "scheduledDaysUntilDue",
    "IsScheduledDueDateLocked": "isScheduledDueDateLocked",
}
HANDLED = {
    "attributes", "Id", "StepName", "StepTitle", "StepComments", "Type", "TypeDetail",
    "ParentStepName", "SubCadenceName", "HasVariant", "ActionCadenceId",
} | set(ATTR)
EMAIL = {"SendAnEmail", "AutoSendAnEmail"}
# Every column the references/update.md step query selects. A step row missing one
# (or missing the response's "attributes") was retyped, not copied from the response.
STEP_COLUMNS = (
    "Id", "StepName", "StepTitle", "StepComments", "Type", "TypeDetail", "ParentStepName",
    "SubCadenceName", "ScheduledDaysUntilStart", "ScheduledStartTimeInMinutes",
    "ScheduledStartDelayInMinutes", "ScheduledDaysUntilDue", "IsScheduledDueDateLocked",
    "TemplateId", "ChainedCadenceId", "ScreenFlowReference", "MessageType", "HasVariant",
    "IsThreaded", "BranchDefaultStepName", "GoToStepName", "GoToStepIntervalInMinutes",
    "GoToStepIterationLimit",
)


def empty(v):
    return v is None or v is False or v == "" or v == 0


class WaitStepError(Exception):
    pass


class RawReadError(Exception):
    pass


def check_raw(cur):
    bad = []
    for s in cur["steps"]:
        missing = [c for c in ("attributes",) + STEP_COLUMNS if c not in s]
        if missing:
            bad.append(f"{s.get('StepTitle') or s.get('StepName') or s.get('Id')}: missing {', '.join(missing)}")
    if bad:
        raise RawReadError(
            "steps in current.json are not the query response's records as returned - "
            "copy the records array exactly, with every column and attributes: " + "; ".join(bad)
        )


def build(cur):
    check_raw(cur)
    wait_steps = [s.get("StepTitle") or s["StepName"] for s in cur["steps"] if s["Type"] == "Wait"]
    if wait_steps:
        raise WaitStepError(
            "cadence has a deprecated Wait step - cannot update: " + ", ".join(wait_steps)
        )
    rules_by_step, tracks, at_risk = {}, {}, []
    for r in cur.get("rules", []):
        rules_by_step.setdefault((r.get("ActionCadenceStep") or {}).get("StepName"), []).append(r)
    for s in cur["steps"]:
        t = s["Type"]
        st = {"id": s["Id"], "stepName": s["StepName"], "type": t}
        if t != "Root" and s.get("StepTitle"):
            st["stepTitle"] = s["StepTitle"]
        if t == "SubRoot":
            st["stepTitle"] = s.get("SubCadenceName") or s["StepName"]
        if t != "Root" and s.get("ParentStepName"):
            st["parentStepName"] = s["ParentStepName"]
        attrs = {}
        for col, key in ATTR.items():
            v = s.get(col)
            if col == "IsThreaded":
                if t in EMAIL and v:
                    attrs[key] = True
                continue
            if col in ("ScheduledDaysUntilDue", "IsScheduledDueDateLocked"):
                if t not in ("Root", "SubRoot") and v not in (None, 0, False):
                    attrs[key] = v
                continue
            if col == "TemplateId" and s.get("HasVariant"):
                continue
            if v is not None:
                attrs[key] = v
        if ("scheduledDaysUntilStart" in attrs) != ("scheduledStartTimeInMinutes" in attrs):
            attrs.setdefault("scheduledDaysUntilStart", 0)
            attrs.setdefault("scheduledStartTimeInMinutes", 600)
            at_risk.append(f"{s['StepName']}: timing pair incomplete in read; filled default - confirm")
        if attrs:
            st["stepAttributes"] = attrs
        if s.get("HasVariant"):
            vs = cur.get("variants", {}).get(s["Id"])
            if not vs:
                at_risk.append(f"{s.get('StepTitle') or s['StepName']}: HasVariant=true but variants not read - BLOCK")
            else:
                st["variants"] = [{"templateId": v["TemplateId"], "splitPercentage": v["SplitPercentage"]} for v in vs]
        rr = rules_by_step.get(s["StepName"], [])
        if t == "Root" and rr:
            st["rules"] = [{"ruleName": r["RuleName"], "globalEventType": r["GlobalEventType"]} for r in rr]
        if t == "SubRoot" and rr:
            conds = [
                {"ruleConditionName": c["RuleConditionName"], "value": c["Value"]}
                for r in rr
                for c in ((r.get("ActionCadenceRuleConditions") or {}).get("records") or [])
            ]
            st["rules"] = [{"ruleName": rr[0]["RuleName"], "ruleConditions": conds}]
        for col, v in s.items():
            if col not in HANDLED and not empty(v):
                at_risk.append(f"{s.get('StepTitle') or s['StepName']}: {col}={v!r} has no known body mapping - may be cleared")
        tracks.setdefault(s.get("SubCadenceName"), []).append(st)
    cadences = [
        {"isMainCadence": n is None, "subCadenceName": n, "steps": st}
        for n, st in sorted(tracks.items(), key=lambda kv: kv[0] is not None)
    ]
    c = cur["cadence"]
    body = {"name": c["Name"], "folderId": c["FolderId"], "cadences": cadences}
    if c.get("Description"):
        body["description"] = c["Description"]
    return body, at_risk


def index(body):
    return {s["id"]: s for tr in body["cadences"] for s in tr["steps"] if "id" in s}


def flat(s):
    f = {k: v for k, v in s.items() if k != "stepAttributes"}
    f.update({"stepAttributes." + k: v for k, v in (s.get("stepAttributes") or {}).items()})
    return f


def check(base, new, appr):
    p = []
    for k in ("name", "description", "folderId"):
        if base.get(k) != new.get(k) and k not in appr.get("cadenceFieldsChanged", []):
            p.append(f"cadence {k}: {base.get(k)!r} -> {new.get(k)!r} not approved")
    if "cadenceId" in new:
        p.append("body contains cadenceId - remove it")
    for t in {x.get("subCadenceName") for x in base["cadences"]} - {x.get("subCadenceName") for x in new["cadences"]}:
        if t not in appr.get("removedTracks", []):
            p.append(f"track {t} would be DELETED - not approved")
    for t in {x.get("subCadenceName") for x in new["cadences"]} - {x.get("subCadenceName") for x in base["cadences"]}:
        if t not in appr.get("addedTracks", []):
            p.append(f"track {t} would be ADDED - not approved")
    bi, ni = index(base), index(new)
    for sid, s in bi.items():
        name = s.get("stepTitle") or s["stepName"]
        if sid not in ni:
            if sid not in appr.get("removedStepIds", []):
                p.append(f"step '{name}' would be DELETED - not approved")
            continue
        ok = set(appr.get("changed", {}).get(sid, []))
        a, b = flat(s), flat(ni[sid])
        for k in set(a) | set(b):
            if a.get(k) != b.get(k) and k not in ok:
                p.append(f"step '{name}': {k} {a.get(k)!r} -> {b.get(k)!r} not approved")
    for tr in new["cadences"]:
        for s in tr["steps"]:
            if "id" not in s and s["stepName"] not in appr.get("addedStepNames", []):
                name = s.get("stepTitle") or s["stepName"]
                p.append(f"step '{name}' would be ADDED - not approved")
    return p


def records(path):
    with open(path) as f:
        x = json.load(f)
    if isinstance(x, dict) and "body" in x:
        x = x["body"]
    if isinstance(x, dict) and "records" in x:
        x = x["records"]
    if not isinstance(x, list):
        raise RawReadError(f"{path}: not a query response or records array")
    return x


def from_raw(paths):
    cad = records(paths[0])
    if len(cad) != 1:
        raise RawReadError(f"{paths[0]}: expected exactly one ActionCadence row, got {len(cad)}")
    nested = cad[0].get("ActionCadenceSteps")
    if isinstance(nested, dict):  # cadence-plus-steps read: the steps came back inside the cadence row
        steps, rest = nested.get("records") or [], paths[1:]
    else:
        steps, rest = records(paths[1]), paths[2:]
    cur = {"cadence": cad[0], "steps": steps, "rules": records(rest[0]), "variants": {}}
    for vp in rest[1:]:
        for v in records(vp):
            sid = v.get("ActionCadenceStepId") or (v.get("ActionCadenceStep") or {}).get("Id")
            cur["variants"].setdefault(sid, []).append(v)
    return cur


def track_chain(steps):
    kids = {s.get("parentStepName"): s for s in steps if s.get("parentStepName")}
    head = next(s for s in steps if s["type"] in ("Root", "SubRoot"))
    out, cur = [], head
    while cur["stepName"] in kids:
        cur = kids[cur["stepName"]]
        out.append(cur)
    return out


def apply_changes(base, spec):
    import copy
    new = copy.deepcopy(base)
    appr = {"removedStepIds": [], "removedTracks": [], "addedStepNames": [], "addedTracks": [],
            "changed": {}, "cadenceFieldsChanged": []}
    notes = []
    for k, v in (spec.get("cadence") or {}).items():
        if k not in ("name", "description", "folderId"):
            raise SystemExit(f"cadence field {k} not supported")
        new[k] = v
        appr["cadenceFieldsChanged"].append(k)
    ni = index(new)
    want = spec.get("steps") or {}
    for sid in want:
        if sid not in ni:
            raise SystemExit(f"step {sid} not in the cadence")
    for tr in new["cadences"]:
        chain = track_chain(tr["steps"])
        abs_day, d = {}, 0
        for s in chain:
            d += (s.get("stepAttributes") or {}).get("scheduledDaysUntilStart") or 0
            abs_day[s["id"] if "id" in s else s["stepName"]] = d
        target = dict(abs_day)
        for s in chain:
            ch = want.get(s.get("id"), {})
            if "day" in ch:
                target[s["id"]] = int(ch["day"])
        prev = 0
        for s in chain:
            key = s["id"] if "id" in s else s["stepName"]
            gap = target[key] - prev
            if gap < 0:
                raise SystemExit(f"step '{s.get('stepTitle')}' would start before the step ahead of it (Day {target[key]} < Day {prev})")
            prev = target[key]
            attrs = s.setdefault("stepAttributes", {})
            old = attrs.get("scheduledDaysUntilStart")
            if (old or 0) != gap:
                attrs["scheduledDaysUntilStart"] = gap
                attrs.setdefault("scheduledStartTimeInMinutes", 600)
                appr["changed"].setdefault(s["id"], []).append("stepAttributes.scheduledDaysUntilStart")
                if "scheduledStartTimeInMinutes" not in (old_attrs := (index(base)[s["id"]].get("stepAttributes") or {})):
                    appr["changed"][s["id"]].append("stepAttributes.scheduledStartTimeInMinutes")
                notes.append(f"{s.get('stepTitle')}: Day {abs_day[key]} -> Day {target[key]} (gap {old or 0} -> {gap})")
    for sid, ch in want.items():
        s = ni[sid]
        for k, v in ch.items():
            if k == "day":
                continue
            if k.startswith("stepAttributes."):
                s.setdefault("stepAttributes", {})[k.split(".", 1)[1]] = v
            elif k == "stepComments":
                s.setdefault("stepAttributes", {})["stepComments"] = v
                k = "stepAttributes.stepComments"
            elif k == "stepTitle":
                s[k] = v
            else:
                raise SystemExit(f"step field {k} not supported by apply - edit by hand")
            appr["changed"].setdefault(sid, []).append(k)
            notes.append(f"{s.get('stepTitle') or sid}: {k} -> {v!r}")
    return new, appr, notes


if __name__ == "__main__":
    if sys.argv[1] == "build-raw":
        try:
            body, risk = build(from_raw(sys.argv[2:]))
        except (WaitStepError, RawReadError) as e:
            print("BLOCKED: " + str(e), file=sys.stderr)
            sys.exit(1)
        print(json.dumps(body, indent=2))
        for r in risk:
            print("AT RISK: " + r, file=sys.stderr)
    elif sys.argv[1] == "apply":
        with open(sys.argv[2]) as f:
            base = json.load(f)
        with open(sys.argv[3]) as f:
            spec = json.load(f)
        new, appr, notes = apply_changes(base, spec)
        with open("new_body.json", "w") as f:
            json.dump(new, f, indent=2)
        with open("approved.json", "w") as f:
            json.dump(appr, f, indent=2)
        for n in notes:
            print("CHANGE: " + n)
        p = check(base, new, appr)
        print("OK - only approved changes" if not p else "BLOCKED:\n- " + "\n- ".join(p))
        sys.exit(1 if p else 0)
    elif sys.argv[1] == "build":
        with open(sys.argv[2]) as source:
            current = json.load(source)
        try:
            body, risk = build(current)
        except (WaitStepError, RawReadError) as e:
            print("BLOCKED: " + str(e), file=sys.stderr)
            sys.exit(1)
        print(json.dumps(body, indent=2))
        for r in risk:
            print("AT RISK: " + r, file=sys.stderr)
    elif sys.argv[1] == "check":
        docs = []
        for path in sys.argv[2:5]:
            with open(path) as f:
                docs.append(json.load(f))
        p = check(*docs)
        print("OK - only approved changes" if not p else "BLOCKED:\n- " + "\n- ".join(p))
        sys.exit(1 if p else 0)
