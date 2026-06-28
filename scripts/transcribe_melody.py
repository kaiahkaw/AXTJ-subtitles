#!/usr/bin/env python3
"""
Transcribe Melody 2023-04 episode using faster-whisper.
Writes progress to stderr, final transcript to /tmp/melody_transcript.txt
"""
import sys, json, time
from faster_whisper import WhisperModel

audio_path = "/tmp/melody2023.webm"
output_path = "/tmp/melody_transcript.txt"

print("[stderr] Loading model...", file=sys.stderr, flush=True)
model = WhisperModel("base", device="cpu", cpu_threads=4, num_workers=2)
print("[stderr] Model loaded. Transcribing...", file=sys.stderr, flush=True)

start_t = time.time()
segments, info = model.transcribe(
    audio_path,
    language="zh",
    beam_size=5,
    vad_filter=True,
)

count = 0
with open(output_path, "w", encoding="utf-8") as f:
    f.write(f"# Melody 2023-04 | Language: {info.language} (p={info.language_probability:.2f}) | Duration: {info.duration:.1f}s\n\n")
    for seg in segments:
        f.write(f"[{seg.start:.1f}s -> {seg.end:.1f}s] {seg.text.strip()}\n")
        count += 1
        if count % 20 == 0:
            elapsed = time.time() - start_t
            pct = seg.end / info.duration * 100 if info.duration else 0
            print(f"[stderr] Progress: {pct:.0f}% ({count} segments, {elapsed:.0f}s elapsed)", file=sys.stderr, flush=True)

elapsed = time.time() - start_t
print(f"[stderr] DONE in {elapsed:.0f}s. Wrote {count} segments to {output_path}", file=sys.stderr, flush=True)
