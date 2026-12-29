#!/bin/bash
# Loopback test: aahu (host build) against fakephone.py over TCP.
# Checks protocol steps and that the decoded video frames are identical.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
AA=$HOME/.cache/dh-lab/aa
W=$AA/test; mkdir -p "$W"; cd "$W"
[ -f phone.pem ] || openssl req -x509 -newkey rsa:2048 -nodes -keyout phone.key -out phone.pem -days 3650 -subj /CN=phone 2>/dev/null
if [ ! -s test.h264 ]; then
  $HOME/.cache/dh-lab/ffmpeg -v error -y -f lavfi -i testsrc=size=1280x720:rate=30 -t 2 \
    -pix_fmt yuv420p -c:v libx264 -profile:v baseline -bsf:v h264_mp4toannexb -f h264 test.h264
fi
[ -s test.h264 ] || { echo "no test video"; exit 1; }
rm -f got.h264 got.pcm got-speech.pcm mix.log
PORT=$((20000 + RANDOM % 20000))
"$AA/venv/bin/python" "$HERE/fakephone.py" $PORT phone.pem phone.key test.h264 > phone.log 2>&1 &
PH=$!
sleep 0.5
# AAHU_GUEST=1: run the head-unit i386 binary with the guest rootfs loader and libraries
if [ "${AAHU_GUEST:-}" = 1 ]; then
  # Same i386 build, relinked with the guest rootfs loader as interpreter and guest libs as rpath,
  # so it runs as a normal exec (running ld.so by hand hands the program a broken environ).
  HUBIN=("$AA/build/aahu-i386-guesttest")
else
  HUBIN=("$AA/build/aahu-host")
fi
# AAHU_AUDIO=1: audio over AA (-a); default: audio stays on Bluetooth (no AA audio channels)
AUD=(); [ "${AAHU_AUDIO:-}" = 1 ] && AUD=(-a -A "cat > $W/got.pcm")
timeout 30 "${HUBIN[@]}" -1 -t 127.0.0.1:$PORT -V "cat > $W/got.h264" "${AUD[@]}" \
  -S "cat >> $W/got-speech.pcm" -M "cat >> $W/mix.log" > hu.log 2>&1
HU=$?
if [ "$HU" -ne 0 ]; then kill "$PH" 2>/dev/null || true; fi
wait "$PH"; P=$?
cat phone.log
echo "--- head unit log (tail)"; tail -8 hu.log
echo "--- aahu exit $HU, fakephone exit $P"
# The receiver may insert AUD and replay parameter sets. Compare decoded pixels,
# keeping the synthetic fragmentation probe out of the decoder.
"$AA/venv/bin/python" - "$HOME/.cache/dh-lab/ffmpeg" <<'PYTEST' || exit 1
import re
import subprocess
import sys
from pathlib import Path

def decode(data):
    result = subprocess.run(
        [sys.argv[1], '-v', 'error', '-xerror', '-f', 'h264', '-i', '-',
         '-map', '0:v', '-f', 'framemd5', '-'],
        input=data, stdout=subprocess.PIPE, check=True)
    return [line.split(b',')[-1] for line in result.stdout.splitlines() if line.startswith(b'0,')]

probe = b'\x00\x00\x00\x01\x65' + b'\x88' * 40000
video = Path('got.h264').read_bytes()
if not video.endswith(probe):
    sys.exit('fragmented video payload mismatch')
expected = decode(Path('test.h264').read_bytes())
if len(expected) < 60 or decode(video[:-len(probe)]) != expected:
    sys.exit('decoded frame count or pixels differ')
print('identical decoded frames:', len(expected))

# Match every PCM byte in order, allowing only complete 16-bit silence samples
# around each prompt while the mixer opens and drains.
silence = b'(?:\x00\x00)*'
speech = Path('got-speech.pcm').read_bytes()
if not re.fullmatch(silence + b'\x01{9600}' + silence + b'\x02{9600}' + silence, speech):
    sys.exit('speech sink: missing, reordered or altered prompt samples')
print('speech sink: 2 prompts, 19200 payload bytes')
PYTEST
if [ "${AAHU_AUDIO:-}" = 1 ]; then
  [ "$(stat -c %s got.pcm)" = 4096 ] && echo "audio sink: 4096 bytes" || { echo "audio sink: wrong size"; exit 1; }
else
  [ ! -e got.pcm ] && grep -q 'media over Bluetooth' hu.log && echo "audio: Bluetooth mode, no AA audio sink" || { echo "audio mode check failed"; exit 1; }
fi
[ "$(tr '\n' ' ' < mix.log 2>/dev/null)" = "on 5 off 5 on 5 off 5 " ] && echo "speaker mix: on/off per prompt" || { echo "speaker mix: wrong ($(tr '\n' ' ' < mix.log 2>/dev/null))"; exit 1; }
"$HOME/.cache/dh-lab/ffmpeg" -v error -y -f h264 -i got.h264 -vf 'select=eq(n\,30)' -frames:v 1 "$HERE/frame30.png" || exit 1
[ "$HU" = 0 ] && [ "$P" = 0 ] && echo LOOPBACK PASS
