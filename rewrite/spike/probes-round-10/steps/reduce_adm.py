#!/usr/bin/env python3
"""Reduce the round-10 adm (P10-13) hook logs to repo evidence.

Keeps only probe-owned text. Replaces the home directory prefix with ~.
Never copies a value of an environment variable, only the recorded name list.
Output: one JSONL per session plus a post-run run-record extract.
"""
import glob
import json
import os
import re

S = os.environ["HOME"] + "/.vsdd-probes/round-10-steps.MI4pe8"
OUT = os.environ["HOME"] + "/dev2/vsdd-factory/rewrite/spike/probes-round-10/steps/P10-13"
HOME = os.environ["HOME"]


def scrub(x):
    if isinstance(x, str):
        return x.replace(HOME, "~")
    if isinstance(x, list):
        return [scrub(v) for v in x]
    if isinstance(x, dict):
        return {k: scrub(v) for k, v in x.items()}
    return x


def reduce_payload(p):
    keep = {k: p[k] for k in p.keys()}
    ti = keep.get("tool_input")
    if isinstance(ti, dict):
        slim = {}
        for k, v in ti.items():
            if k == "prompt":
                slim[k] = v[:60] + "…" if len(v) > 60 else v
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
    }
    for rec in rr.get("records", []):
        out["records"].append({
            "file": rec.get("file"),
            "size_bytes": rec.get("size_bytes"),
            "error": rec.get("error"),
            "runId": rec.get("runId"),
            "status": rec.get("status"),
            "entries": rec.get("entries"),
            "match_agentid": rec.get("match_agentid"),
            "match_spike_label": rec.get("match_spike_label"),
        })
    out["watch"] = rr.get("watch")
    return scrub(out)


def reduce_record(r):
    o = {"ts": r.get("ts"), "event": r.get("event"),
         "payload": reduce_payload(r.get("payload", {}))}
    if "runrec_at_event" in r:
        o["runrec_at_event"] = reduce_runrec(r.get("runrec_at_event"))
    return o


def main():
    os.makedirs(OUT, exist_ok=True)
    for stem in ("admA", "admB"):
        dst = os.path.join(OUT, f"{stem}-events.jsonl")
        with open(dst, "w", encoding="utf-8") as out:
            for line in open(f"{S}/logs/{stem}-log.jsonl"):
                r = json.loads(line)
                rec = reduce_record(r)
                out.write(json.dumps(rec) + "\n")
        print(stem, "->", dst)
    after = {"sessionFolders": []}
    for sid, stem in (("5e059ac4-44fe-4b73-91f2-7f11df92ca47", "admA"),
                      ("3e5aa2e1-a42d-449c-95fb-e1217d35c124", "admB")):
        sessdir = f"{HOME}/.claude/projects/-Users-<home>--vsdd-probes-round-10-steps-MI4pe8-proj/{sid}"
        entry = {"stem": stem, "sessionIdShort": sid[:8], "workflowsEntriesAfter": sorted(os.listdir(f"{sessdir}/workflows"))}
        for p in glob.glob(f"{sessdir}/workflows/wf_*.json"):
            d = json.load(open(p))
            entry["runRecordAfter"] = {
                "file": os.path.basename(p),
                "status": d.get("status"),
                "agentEntries": [
                    {"index": e.get("index"), "label": e.get("label"), "agentId": e.get("agentId"),
                     "state": e.get("state"), "agentType": e.get("agentType")}
                    for e in d.get("workflowProgress", []) if e.get("type") == "workflow_agent"],
                "result": d.get("result"),
            }
        after["sessionFolders"].append(entry)
    with open(os.path.join(OUT, "run-records-after.json"), "w", encoding="utf-8") as fh:
        json.dump(after, fh, indent=1)
        fh.write("\n")
    print("after ->", os.path.join(OUT, "run-records-after.json"))


if __name__ == "__main__":
    main()
