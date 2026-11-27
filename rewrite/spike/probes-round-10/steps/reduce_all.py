#!/usr/bin/env python3
"""Reduce all round-10 steps-group probe evidence into the repo folder.

Home directory prefix becomes ~. Only probe-owned text is copied: reduced hook
records and run-record extracts. No transcript, no status line, no environment
values, no credential fields.
"""
import glob
import json
import os

S = os.environ["HOME"] + "/.vsdd-probes/round-10-steps.MI4pe8"
ROOT = os.environ["HOME"] + "/dev2/vsdd-factory/rewrite/spike/probes-round-10/steps"
HOME = os.environ["HOME"]
SLUG = "-Users-<home>--vsdd-probes-round-10-steps-MI4pe8-proj"


def scrub(x):
    if isinstance(x, str):
        return x.replace(HOME, "~")
    if isinstance(x, list):
        return [scrub(v) for v in x]
    if isinstance(x, dict):
        return {k: scrub(v) for k, v in x.items()}
    return x


def session_of(stem):
    r = json.load(open(f"{S}/logs/{stem}-result.json"))
    return r.get("session_id")


def reduce_payload(p):
    keep = dict(p)
    ti = keep.get("tool_input")
    if isinstance(ti, dict):
        slim = {}
        for k, v in ti.items():
            if k == "prompt" and isinstance(v, str) and len(v) > 60:
                slim[k] = v[:60] + "…"
            else:
                slim[k] = v
        keep["tool_input"] = slim
    return scrub(keep)


def reduce_runrec(rr):
    if not rr:
        return None
    out = {
        "workflows_dir_entries": rr.get("workflows_dir_entries"),
        "records": [],
        "watch": rr.get("watch"),
    }
    for rec in rr.get("records", []):
        out["records"].append({
            "file": rec.get("file"), "size_bytes": rec.get("size_bytes"),
            "error": rec.get("error"), "runId": rec.get("runId"), "status": rec.get("status"),
            "entries": rec.get("entries"),
            "match_agentid": rec.get("match_agentid"),
            "match_spike_label": rec.get("match_spike_label"),
        })
    return scrub(out)


def reduce_log(stem):
    lines = []
    for line in open(f"{S}/logs/{stem}-log.jsonl"):
        r = json.loads(line)
        o = {"ts": r["ts"], "event": r["event"], "payload": reduce_payload(r["payload"])}
        if "runrec_at_event" in r:
            o["runrec_at_event"] = reduce_runrec(r["runrec_at_event"])
        lines = lines + [json.dumps(o)]
    return lines


def wf_record(session_id):
    d = f"{HOME}/.claude/projects/{SLUG}/{session_id}/workflows"
    for p in glob.glob(f"{d}/wf_*.json"):
        data = json.load(open(p))
        return {
            "file": os.path.basename(p), "status": data.get("status"),
            "workflowName": data.get("workflowName"),
            "result": data.get("result"),
            "agentEntries": [
                {"index": e.get("index"), "label": e.get("label"), "agentId": e.get("agentId"),
                 "state": e.get("state"), "agentType": e.get("agentType"),
                 "startedAt": e.get("startedAt"), "durationMs": e.get("durationMs"),
                 "toolCalls": e.get("toolCalls")}
                for e in data.get("workflowProgress", [])
                if e.get("type") == "workflow_agent"],
        }
    return None


def w(name, text):
    path = os.path.join(ROOT, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    print("wrote", path, len(text), "bytes")


def main():
    # ---- P10-13 (admA, admB) ----
    for stem in ("admA", "admB"):
        w(f"P10-13/{stem}-events.jsonl", "\n".join(reduce_log(stem)) + "\n")
    after = {"sessions": []}
    for stem in ("admA", "admB"):
        sid = session_of(stem)
        sessdir = f"{HOME}/.claude/projects/{SLUG}/{sid}"
        entry = {"stem": stem, "sessionIdShort": sid[:8],
                 "workflowsEntriesAfter": sorted(os.listdir(f"{sessdir}/workflows"))}
        for p in glob.glob(f"{sessdir}/workflows/wf_*.json"):
            d = json.load(open(p))
            entry["runRecordAfter"] = {
                "file": os.path.basename(p), "status": d.get("status"),
                "agentEntries": [
                    {"index": e.get("index"), "label": e.get("label"), "agentId": e.get("agentId"),
                     "state": e.get("state"), "agentType": e.get("agentType")}
                    for e in d.get("workflowProgress", []) if e.get("type") == "workflow_agent"],
                "result": d.get("result"),
            }
        after["sessions"].append(entry)
    w("P10-13/run-records-after.json", json.dumps(after, indent=1) + "\n")

    # ---- P10-4 (bud, bud2) ----
    bud = []
    for stem, cap in (("bud", 1), ("bud2", 0.05)):
        sid = session_of(stem)
        rec = wf_record(sid)
        r = json.load(open(f"{S}/logs/{stem}-result.json"))
        bud.append({"stem": stem, "sessionMaxBudgetUsd": cap,
                    "session_cost_usd": r.get("total_cost_usd"),
                    "facts": rec["result"]["facts"], "echoed": rec["result"]["echoed"]})
    w("P10-4/bud-bud2-run-records.json", json.dumps(bud, indent=1) + "\n")

    # ---- P10-6 (schem2; the first schem run was voided) ----
    sid = session_of("schem2")
    rec = wf_record(sid)
    w("P10-6/schem2-run-record.json", json.dumps(
        {"stem": "schem2", "runRecord": rec}, indent=1) + "\n")
    keep = []
    for line in reduce_log("schem2"):
        o = json.loads(line)
        if (o["event"] == "PreToolUse" and o["payload"].get("tool_name") == "StructuredOutput") \
                or o["event"] == "SubagentStart":
            keep.append(o)
    w("P10-6/schem2-structured-output.jsonl", "\n".join(json.dumps(x) for x in keep) + "\n")

    # ---- P10-5 (wid, wid2) ----
    runs = []
    for stem in ("wid", "wid2"):
        try:
            sid = session_of(stem)
        except Exception:
            continue
        rec = wf_record(sid)
        if not rec:
            continue
        r = json.load(open(f"{S}/logs/{stem}-result.json"))
        es = rec["agentEntries"]
        iv = sorted((e["startedAt"], e["startedAt"] + e["durationMs"]) for e in es)
        events = []
        for a, b in iv:
            events += [(a, 1), (b, -1)]
        events.sort(key=lambda x: (x[0], x[1]))
        cur = mx = 0
        for t, dd in events:
            cur += dd
            mx = max(mx, cur)
        runs.append({
            "stem": stem, "session_cost_usd": r.get("total_cost_usd"),
            "workflowName": rec.get("workflowName"), "status": rec.get("status"),
            "entries": len(es), "max_concurrent_observed": mx,
            "first_start_ms": min(a for a, _ in iv), "last_start_ms": max(a for a, _ in iv),
            "span_ms": max(b for _, b in iv) - min(a for a, _ in iv),
            "states": {k: sum(1 for e in es if e["state"] == k) for k in {e["state"] for e in es}},
            "returned_count": rec["result"].get("count"),
            "files_written": "wid-1.txt .. wid-20.txt in the project root, contents WID-CONTENT-<i>",
            "perEntry": [{"label": e["label"], "state": e["state"], "startedAt": e["startedAt"],
                          "durationMs": e["durationMs"]} for e in es],
        })
    w("P10-5/wid-run-record-progress.json", json.dumps(runs, indent=1) + "\n")


if __name__ == "__main__":
    main()
