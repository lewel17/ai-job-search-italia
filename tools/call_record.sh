#!/bin/zsh
# Record a call's audio to recordings/ (git-ignored) until you press Ctrl+C. macOS only.
#
# Usage: tools/call_record.sh acme            -> recordings/2026-11-12_1130_acme.m4a
#        AUDIO_DEVICE="BlackHole + Mic" tools/call_record.sh acme
#
# AUDIO_DEVICE is an avfoundation audio device name or index (default 0, the built-in mic).
# List devices with tools/mic_test.sh --list. With the built-in mic, use the laptop speakers
# (no headphones) so the other person's voice is picked up too.
# ALWAYS tell the other person you are recording, and stop if they say no.
set -e
cd "$(dirname "$0")/.."
NAME=${1:-call}
DEVICE=${AUDIO_DEVICE:-0}
PY=${CALLNOTES_PY:-$HOME/.venvs/callnotes/bin/python}
FF=$("$PY" -c "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())")
mkdir -p recordings
OUT="recordings/$(date +%Y-%m-%d_%H%M)_${NAME}.m4a"
echo "Registro da: $DEVICE"
echo "File: $OUT"
echo "Premi Ctrl+C per fermare."
"$FF" -nostdin -hide_banner -loglevel warning -f avfoundation -i ":$DEVICE" -ac 1 -ar 16000 -c:a aac -b:a 64k "$OUT" || true
echo "Salvato: $OUT"
echo "Ora trascrivi con: $PY tools/call_notes.py $OUT"
