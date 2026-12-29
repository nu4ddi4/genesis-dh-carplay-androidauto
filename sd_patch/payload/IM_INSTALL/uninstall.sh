#!/bin/sh
# Safely remove Dongle-Free iPhone Mirror (/rw_data/imirror) and its myip.sh hook.
export PATH=/sbin:/usr/sbin:/bin:/usr/bin:$PATH
R=${IM_ROOT:-}
DST=$R/rw_data/imirror
M=$R/home/meego/myip.sh
# Refuse ambiguous ranges before any legacy sed/awk remover can truncate myip.sh.
valid_hooks() {
  [ ! -L "$1" ] || return 1
  [ -e "$1" ] || return 0
  [ -f "$1" ] && awk '
    /^# (>>>|<<<) (aahu|dhcp|imirror)/ {
      if ($3 !~ /^(aahu|dhcp|imirror)$/) exit 1
      if ($2 == ">>>") {
        if (block != "") exit 1
        block = $3
      } else {
        if (block != $3) exit 1
        block = ""
      }
    }
    END { if (block != "") exit 1 }
  ' "$1"
}
valid_hooks "$M" || { echo "Unsafe hook markers or unreadable $M" >&2; exit 1; }
[ -n "$R" ] || [ "$(id -u)" = 0 ] || { echo "[iPhone미러 제거] root 필요"; exit 1; }
if [ -z "$R" ]; then
  if [ -f /tmp/imirror-start.pid ]; then
    P=$(cat /tmp/imirror-start.pid 2>/dev/null)
    case "$P" in ''|*[!0-9]*) ;; *)
      if [ -r "/proc/$P/cmdline" ] && tr '\0' ' ' < "/proc/$P/cmdline" 2>/dev/null | grep -q 'start-im\.sh'; then
        kill "$P" 2>/dev/null
      fi
    ;; esac
    rm -f /tmp/imirror-start.pid
  fi
  for p in $(pidof imirror 2>/dev/null); do kill "$p" 2>/dev/null; done
  rm -f /tmp/im-active /tmp/im-status.txt /tmp/im.fifo 2>/dev/null
fi
if [ -f "$M" ]; then
  if grep -q '^# >>> imirror' "$M" && grep -q '^# <<< imirror' "$M"; then
    awk '/^# >>> imirror/{skip=1;next} /^# <<< imirror/{skip=0;next} !skip{print}' "$M" > "$M.tmp" && mv -f "$M.tmp" "$M" || exit 1
    chmod 755 "$M" || exit 1
  fi
fi
case "$DST" in
  */rw_data/imirror) rm -rf "$DST" || exit 1 ;;
esac
sync || exit 1
echo "[iPhone미러 제거] 완료"
