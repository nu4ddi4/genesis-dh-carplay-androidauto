#!/bin/sh
# Android Auto AA-first on-demand voice/system audio sink wrapper (v7.9):
# 1. Closes inherited FDs 3..9 (strictly < 10 for POSIX dash safety).
# 2. Ensures ALSA card 0 Line-Out Playback Switch (numid=3) is unmuted (on,on) because stock AppNavi
#    sets Line-Out=off,off on mute/StopWave, which hardware-mutes plughw:0,0!
# 3. Uses 320ms ALSA buffer (40ms period) to eliminate mid-start silence gaps while keeping stutter-free playback,
#    and logs bounded genuine ALSA errors (EBUSY...) to /tmp/aa-voice-err.log.
export PATH=/sbin:/usr/sbin:/bin:/usr/bin:$PATH
for fd in /proc/$$/fd/*; do
  f=${fd##*/}
  case "$f" in ''|*[!0-9]*) continue ;; esac
  [ "$f" -gt 2 ] && [ "$f" -lt 10 ] && eval "exec $f>&-" 2>/dev/null
done
DEV=${AAHU_VOICE_DEV:-plughw:0,0}
case "$DEV" in
  plughw:0*|hw:0*|default)
    if command -v amixer >/dev/null 2>&1; then
      if amixer -c 0 cget numid=3 2>/dev/null | grep -q 'values=off'; then
        amixer -c 0 -q cset numid=3 on,on >/dev/null 2>&1 || true
      fi
    fi
    ;;
esac
# Sample once per failed open. The DH kernel may expose empty ALSA status files.
log_pcm_owners() {
  /usr/bin/python - "$DEV" <<'PCMEOF'
import glob, os, sys, time
stamp = time.time()
owners = set()
for path in glob.glob('/proc/[0-9]*/fd/*'):
    try:
        pcm = os.readlink(path)
        if not pcm.startswith('/dev/snd/pcm'):
            continue
        pid = path.split('/')[2]
        comm = open('/proc/%s/stat' % pid).read().split('(', 1)[1].rsplit(')', 1)[0]
        owners.add('%s=%s/%r' % (os.path.basename(pcm), pid, comm))
        if len(owners) >= 6:
            break
    except (IOError, OSError, IndexError):
        continue
print('pcm owners ts=%.3f dev=%s %s' % (stamp, sys.argv[1], ' '.join(sorted(owners)) or 'unknown'))
PCMEOF
}
aplay -q -D "$DEV" -t raw -f S16_LE -r 16000 -c 1 --buffer-time=320000 --period-time=40000 - 2>&1 >/dev/null \
  | (
    n=0
    sampled=0
    while IFS= read -r msg; do
      case "$msg" in *pcm.c:24*|*pcm.c:67*|*"Calling My Poll"*) continue ;; esac
      if [ "$n" -lt 40 ]; then
        printf '%.200s\n' "$msg"
        n=$((n+1))
      fi
      case "$msg" in
        *"Device or resource busy"*|*EBUSY*)
          if [ "$sampled" = 0 ]; then
            sampled=1
            log_pcm_owners
          fi ;;
      esac
    done
  ) >>/tmp/aa-voice-err.log 2>/dev/null
exit 0
