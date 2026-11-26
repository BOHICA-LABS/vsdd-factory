#!/bin/bash
# copy-evidence.sh — copy this round's probe files into the repository folder,
# sanitized: home directory folded to ~, credential fields dropped, hook logs
# split at record boundaries so every file stays under 16 KB.
set -eu
S="~/.vsdd-probes/round-9-session.Dj8xfI"
D="~/dev2/vsdd-factory/rewrite/spike/probes-round-9/session"

sanitize() { sed 's|~|~|g'; }

LEG16="g0 g0b g1 hA hB rx1 rx1b rx2 rx3 one-CLAUDECODE one-CLAUDE_CODE_SESSION_ID one-CLAUDE_CODE_MESSAGING_SOCKET one-CLAUDE_CODE_EXECPATH agenv wfleg"
LEG2="p92a p92a2 p92b p92b2"
LEG9="p9a p9c p9d p9d2"
LEG10="a0 a1 a2 a3 aq aq0 aq1 aqp af0 af1 afp"

split_hooklog() { # <src> <dst-prefix>
  python3 - "$1" "$2" <<'PYEOF'
import json, os, sys
src, dst = sys.argv[1], sys.argv[2]
HOME = os.path.expanduser("~")
def flush(lines, part):
    if not lines: return
    with open(f"{dst}-{part:02d}.jsonl", "w") as fh:
        fh.writelines(lines)
if not os.path.exists(src) or os.path.getsize(src) == 0:
    open(dst + "-EMPTY.jsonl", "w").close(); sys.exit(0)
part, size, cur = 1, 0, []
with open(src) as fh:
    for line in fh:
        line = line.replace(HOME, "~")
        cur.append(line); size += len(line)
        if size > 14000:
            flush(cur, part); part += 1; cur, size = [], 0
flush(cur, part)
PYEOF
}

copy_leg() { # <leg> <grp>
  local leg="$1" grp="$2"
  mkdir -p "$D/$grp/$leg"
  split_hooklog "$S/logs/$leg-hooklog.jsonl" "$D/$grp/$leg/hooklog"
  if [ -s "$S/logs/$leg-result.json" ]; then
    python3 -c "
import json
j=json.load(open('$S/logs/$leg-result.json'))
j.pop('credential_expires_at',None)
LONG=380
def fold(v):
    if isinstance(v,str) and len(v)>LONG:
        return [v[i:i+LONG] for i in range(0,len(v),LONG)]
    if isinstance(v,list): return [fold(x) for x in v]
    if isinstance(v,dict): return {k:fold(x) for k,x in v.items()}
    return v
print(json.dumps({k:fold(v) for k,v in j.items()},indent=1))" | sanitize > "$D/$grp/$leg/result-envelope.json"
  fi
  sanitize < "$S/logs/$leg-cmd.txt" | fold -s -w 380 > "$D/$grp/$leg/command.txt"
  cp "$S/logs/$leg-rc.txt" "$D/$grp/$leg/rc.txt"
  if [ -s "$S/logs/$leg-stderr.txt" ]; then
    head -c 4000 "$S/logs/$leg-stderr.txt" | sanitize > "$D/$grp/$leg/stderr-head.txt"
  fi
  python3 -c "
import json
try:
    j=json.load(open('$S/logs/$leg-result.json'))
    print('$leg session_id='+str(j.get('session_id'))+' cost='+str(j.get('total_cost_usd'))+' duration_ms='+str(j.get('duration_ms')))
except Exception:
    print('$leg (no result envelope)')" >> "$D/$grp/SESSIONS.txt"
}

for leg in $LEG16; do copy_leg "$leg" P9-16; done
for leg in $LEG2;  do copy_leg "$leg" P9-2;  done
for leg in $LEG9;  do copy_leg "$leg" P9-9;  done
for leg in $LEG10; do copy_leg "$leg" P9-10; done
sort -u -o "$D/P9-16/SESSIONS.txt" "$D/P9-16/SESSIONS.txt" 2>/dev/null || true
sort -u -o "$D/P9-10/SESSIONS.txt" "$D/P9-10/SESSIONS.txt" 2>/dev/null || true

# P9-14 evidence
mkdir -p "$D/P9-14"
for f in t1-size-before2.txt t1-size-after2.txt t1-marker2.txt \
         t2-size-before2.txt t2-size-after2.txt t2-marker2.txt \
         t3b-size-before.txt t3b-size-after.txt t3b-marker.txt t3-census.txt; do
  [ -f "$S/logs/$f" ] && cp "$S/logs/$f" "$D/P9-14/$f" 2>/dev/null || true
done

# rig scripts, home-folded
mkdir -p "$D/scripts"
for f in run-leg.sh batch1.sh batch1b.sh batch3.sh batch4.sh batch5a.sh batch5b.sh batch6.sh tmux14.sh tmuxt3.sh prep-batch2.sh bootstrap.sh mkpathprompt.sh copy-evidence.sh; do
  [ -f "$S/scripts/$f" ] && sanitize < "$S/scripts/$f" > "$D/scripts/$f"
done
cp "$S/scripts/show-leg.py" "$D/scripts/show-leg.py"
for f in probe.sh probe2.sh probe3.sh; do
  [ -f "$S/project/$f" ] && sanitize < "$S/project/$f" > "$D/scripts/$f"
done
mkdir -p "$D/plugin-files"
rm -rf "$D/plugin-files/p9"
cp -R "$S/plugin" "$D/plugin-files/p9"

echo "evidence copied"
