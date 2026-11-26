#!/bin/sh
[ -n "${P8_GITHOOK}" ] || exit 0
[ -n "${P8_GITLOG}" ] || exit 0
stamp() { printf '{"note":"pc-%s","ts":"%s"}\n' "$1" "$(date -u '+%Y-%m-%dT%H:%M:%S')" >>"${P8_GITLOG}"; }
stamp start
t0=$(date +%s)
git -C "${P8_STATE_WT:?}" add -A >/dev/null 2>&1
git -C "${P8_STATE_WT}" -c user.name=probe -c user.email=probe@example.invalid commit -m "precompact-r8" --quiet >/dev/null 2>&1
rc=$?
t1=$(date +%s)
printf '{"note":"pc-git","rc":%s,"seconds":%s}\n' "$rc" "$((t1 - t0))" >>"${P8_GITLOG}"
stamp end
exit 0
