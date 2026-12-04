"""Transcribe a call recording locally with Whisper (free, offline, Apple Silicon).

One-time setup (a separate venv keeps the heavy deps out of the main workflow):

    python3 -m venv ~/.venvs/callnotes
    ~/.venvs/callnotes/bin/pip install mlx-whisper imageio-ffmpeg

Usage:

    ~/.venvs/callnotes/bin/python tools/call_notes.py recordings/2026-11-12_1130_acme.m4a [--lang it|en]

Writes documents/calls/<recording name>.md with a timestamped transcript (git-ignored).
Then tell Claude "trascrizione pronta: documents/calls/<file>.md" and it writes the summary
and updates the tracker and the application's outcome.md.

Always tell the other person you are recording, and stop if they say no.
"""
import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

MODEL = "mlx-community/whisper-large-v3-turbo"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("--lang", default=None, help="it or en; omit to auto-detect")
    args = ap.parse_args()

    try:
        import imageio_ffmpeg
        import mlx_whisper
    except ImportError:
        sys.exit("Mancano le dipendenze: ~/.venvs/callnotes/bin/pip install mlx-whisper imageio-ffmpeg")

    audio = Path(args.audio)
    if not audio.exists():
        sys.exit(f"File non trovato: {audio}")

    # mlx_whisper calls `ffmpeg` from PATH: expose the bundled binary under that name.
    ff = Path(imageio_ffmpeg.get_ffmpeg_exe())
    shim = Path(tempfile.gettempdir()) / "callnotes-ffbin"
    shim.mkdir(exist_ok=True)
    link = shim / "ffmpeg"
    if not link.exists():
        link.symlink_to(ff)
    os.environ["PATH"] = f"{shim}:{os.environ['PATH']}"

    # Trim leading silence (waiting room before the other person joins). Otherwise
    # Whisper detects the language on silence (often "en") and translates the call.
    trimmed = Path(tempfile.gettempdir()) / f"{audio.stem}_trimmed.wav"
    subprocess.run([str(ff), "-nostdin", "-y", "-loglevel", "error", "-i", str(audio),
                    "-af", "silenceremove=start_periods=1:start_duration=1:start_threshold=-45dB",
                    "-ac", "1", "-ar", "16000", str(trimmed)], check=True)

    print(f"Trascrivo {audio} ... (circa 1 minuto ogni 10 di audio)")
    # condition_on_previous_text=False avoids repeated filler ("Grazie.") on silence.
    # Leave --lang unset for mixed Italian/English calls: forcing "it" made Whisper
    # translate the English part instead of transcribing it.
    result = mlx_whisper.transcribe(
        str(trimmed),
        path_or_hf_repo=MODEL,
        language=args.lang,
        condition_on_previous_text=False,
    )
    trimmed.unlink(missing_ok=True)

    out_dir = Path(__file__).resolve().parent.parent / "documents" / "calls"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{audio.stem}.md"
    lines = [f"# Transcript: {audio.stem}", "", f"Language: {result.get('language')}", ""]
    for seg in result["segments"]:
        m, s = divmod(int(seg["start"]), 60)
        lines.append(f"[{m:02d}:{s:02d}] {seg['text'].strip()}")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Fatto: {out}")


if __name__ == "__main__":
    main()
