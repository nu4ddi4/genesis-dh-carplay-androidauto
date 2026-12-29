#!/bin/sh
# Install Dongle-Free iPhone Mirror (imirror) on the DH head unit (/rw_data/imirror).
export PATH=/sbin:/usr/sbin:/bin:/usr/bin:$PATH
R=${IM_ROOT:-}
SRC=$(cd "$(dirname "$0")" && pwd)
DST=$R/rw_data/imirror
M=$R/home/meego/myip.sh
say() { echo "[iPhone미러 설치] $*"; }
fail() { echo "[iPhone미러 설치] 실패: $*"; exit 1; }
# Line number of the LAST top-level "exit" line (column 0, outside any if/case/loop/brace block), or 0.
# The boot hook is appended at top level, or inserted before this exit - never inside a conditional exit (M3).
hook_exit_lineno() {
  awk '
    function is_open(t) { return (t == "if" || t == "case" || t == "for" || t == "while" || t == "until" || t == "select") }
    {
      n++
      if (depth == 0 && $0 ~ /^exit([ \t]|$)/) last = n
      l = $0
      if (l ~ /^[ \t]*#/) next
      gsub(/[;|&()<>]/, " ", l)
      m = split(l, w, /[ \t]+/)
      for (i = 1; i <= m; i++) {
        t = w[i]
        if (is_open(t)) depth++
        else if (t == "fi" || t == "esac" || t == "done") depth--
        else if (t == "{") depth++
        else if (t == "}") depth--
      }
      if (depth < 0) depth = 0
    }
    END { print last + 0 }
  ' "$1" 2>/dev/null
}
[ -n "$R" ] || [ "$(id -u)" = 0 ] || fail "root 로 실행해야 합니다"
[ -d "$R/rw_data" ] || fail "/rw_data 가 없습니다"
[ -d "$R/home/meego" ] || fail "/home/meego 가 없습니다"
cd "$SRC" || fail "묶음 폴더를 열 수 없습니다"
if command -v md5sum >/dev/null 2>&1; then
  md5sum -c MD5SUMS >/dev/null 2>&1 || { md5sum -c MD5SUMS; fail "묶음 파일이 손상됐습니다"; }
  say "파일 검사 통과"
fi
FILES="imirror run-imirror.sh start-im.sh im-video.sh im-ui.py uninstall.sh imirror.conf.example VERSION"
need=$(( $(cat $FILES | wc -c) / 1024 + 2048 ))
free=$(df -Pk "$R/rw_data" 2>/dev/null | awk 'NR==2 && $4 ~ /^[0-9]+$/ {print $4}')
[ -z "$free" ] || [ "$free" -ge "$need" ] || fail "/rw_data 공간 부족"
mkdir -p "$DST" "$DST/lockdown" || fail "$DST 생성 실패"
chmod 700 "$DST/lockdown" 2>/dev/null || true
for f in $FILES; do
  cp "$SRC/$f" "$DST/.$f.tmp" && mv -f "$DST/.$f.tmp" "$DST/$f" || fail "$f 복사 실패"
done
[ -f "$SRC/MD5SUMS" ] && { cp "$SRC/MD5SUMS" "$DST/.MD5SUMS.tmp" && mv -f "$DST/.MD5SUMS.tmp" "$DST/MD5SUMS" 2>/dev/null; }
chmod 755 "$DST/imirror" "$DST/run-imirror.sh" "$DST/start-im.sh" "$DST/im-video.sh" "$DST/im-ui.py" "$DST/uninstall.sh" || fail "권한 설정 실패"
# M4: do not delete $DST/disable - keep the user's kill switch across install/update
if [ -z "$R" ]; then
  rm -f /tmp/im-nativedec-failed /tmp/im-nativedec-transient 2>/dev/null || true
fi
say "파일 복사: $DST ($(cat "$DST/VERSION"))"
# M1: flush the copied bundle to disk before touching myip.sh (power-loss safety on update)
sync
if [ ! -f "$M" ]; then
  printf '#!/bin/sh\n' > "$M" || fail "$M 생성 실패"
  : > "$DST/created-myip"   # L3: same marker as AA/CP so recovery removes the shell it created
  say "$M 새로 만듦"
fi
[ -f "$DST/myip.sh.before-im" ] || cp -p "$M" "$DST/myip.sh.before-im"
if grep -q '>>> imirror' "$M"; then
  say "시작 줄은 이미 있음"
else
  # M3: build the edited copy in $TMPM, validate it with `sh -n`, then replace myip.sh atomically.
  # Insert before the last TOP-LEVEL exit (never inside an `if ... exit ... fi` or a function).
  TMPM="$DST/.myip.tmp"
  rm -f "$TMPM" 2>/dev/null
  EXIT_LN=$(hook_exit_lineno "$M")
  case "${EXIT_LN:-0}" in ''|*[!0-9]*) EXIT_LN=0 ;; esac
  if [ "$EXIT_LN" -gt 0 ]; then
    awk -v at="$EXIT_LN" '
      NR == at && !done {
        print "# >>> imirror (iPhone USB Mirror): /rw_data/imirror/uninstall.sh removes this block"
        print "[ -x /rw_data/imirror/start-im.sh ] && /rw_data/imirror/start-im.sh </dev/null >/dev/null 2>&1 &"
        print "# <<< imirror"
        done = 1
      }
      { print }
    ' "$M" > "$TMPM" || { rm -f "$TMPM" 2>/dev/null; fail "$M 갱신 실패"; }
  else
    cp "$M" "$TMPM" || { rm -f "$TMPM" 2>/dev/null; fail "$M 갱신 실패"; }
    [ -s "$M" ] && [ -n "$(tail -c 1 "$M")" ] && printf '\n' >> "$TMPM"
    cat >> "$TMPM" <<'EOF'
# >>> imirror (iPhone USB Mirror): /rw_data/imirror/uninstall.sh removes this block
[ -x /rw_data/imirror/start-im.sh ] && /rw_data/imirror/start-im.sh </dev/null >/dev/null 2>&1 &
# <<< imirror
EOF
    [ $? = 0 ] || { rm -f "$TMPM" 2>/dev/null; fail "$M 갱신 실패"; }
  fi
  if ! sh -n "$TMPM" 2>/dev/null; then
    rm -f "$TMPM" 2>/dev/null
    fail "myip.sh 구문 검증 실패 - 원본 $M 유지"
  fi
  chmod 755 "$TMPM" 2>/dev/null || { rm -f "$TMPM" 2>/dev/null; fail "$M 갱신 실패"; }
  mv -f "$TMPM" "$M" || { rm -f "$TMPM" 2>/dev/null; fail "$M 갱신 실패"; }
  say "시작 줄 추가: $M"
fi
chmod 755 "$M"
sync
say "완료. 아이폰 USB 직결 후 [ iPhone Mirror ] 버튼으로 시작 (끄기: /rw_data/imirror/disable)"
