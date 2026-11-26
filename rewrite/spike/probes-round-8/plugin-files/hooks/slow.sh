#!/bin/sh
[ -n "${P8_SLOWMODE}" ] || exit 0
sl_stamp() {
  [ -n "${P8_SLOWLOG}" ] || return 0
  printf '{"note":"slow-%s","ts":"%s","mode":"%s"}\n' "$1" "$(date -u '+%Y-%m-%dT%H:%M:%S')" "${P8_SLOWMODE}" >>"${P8_SLOWLOG}"
}
cat >/dev/null
sl_stamp start
case "${P8_SLOWMODE}" in
  sleep) sleep 30 ;;
  fail)  exit 3 ;;
  *)     : ;;
esac
sl_stamp end
exit 0
