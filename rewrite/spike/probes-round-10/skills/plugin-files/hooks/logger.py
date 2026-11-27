import sys, os, json, time, datetime

def sanitize(o):
    home = os.environ.get("HOME", "")
    def scrub(v):
        if isinstance(v, str):
            if home and home in v:
                v = v.replace(home, "~")
            return v
        if isinstance(v, dict):
            out = {}
            for k, val in v.items():
                kl = str(k).lower()
                if any(w in kl for w in ("token", "key", "secret", "headers")) and isinstance(val, str):
                    out[k] = "<scrubbed>"
                elif kl == "credential_expires_at":
                    continue
                else:
                    out[k] = scrub(val)
            return out
        if isinstance(v, list):
            return [scrub(x) for x in v]
        return v
    return scrub(o)

rec = json.loads(sys.stdin.read() or "{}")
out = {"ts": datetime.datetime.now().isoformat(timespec="milliseconds"),
       "pid": os.getpid(), "payload": sanitize(rec)}
log = os.environ["P10_LOG"]
with open(log, "a") as f:
    f.write(json.dumps(out) + "\n")
print("ok")
