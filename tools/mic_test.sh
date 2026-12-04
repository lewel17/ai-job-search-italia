#!/bin/zsh
# 6-second microphone check before a call (macOS). Run it from a terminal that has mic permission.
#   tools/mic_test.sh          record 6 s from AUDIO_DEVICE (default 0) and print the volume
#   tools/mic_test.sh --list   list the avfoundation audio devices
cd "$(dirname "$0")/.."
DEVICE=${AUDIO_DEVICE:-0}
PY=${CALLNOTES_PY:-$HOME/.venvs/callnotes/bin/python}
FF=$("$PY" -c "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())")
if [[ "$1" == "--list" ]]; then
  "$FF" -hide_banner -f avfoundation -list_devices true -i "" 2>&1 | grep -A20 "audio devices"
  exit 0
fi
mkdir -p recordings
"$FF" -y -nostdin -hide_banner -loglevel warning -f avfoundation -i ":$DEVICE" -t 6 -ac 1 -ar 16000 recordings/mictest.wav
"$FF" -hide_banner -nostdin -i recordings/mictest.wav -af volumedetect -f null - 2>&1 | grep -E "mean_volume|max_volume"
rm -f recordings/mictest.wav
echo "MICTEST_DONE (mean sopra -45 dB = ok)"
