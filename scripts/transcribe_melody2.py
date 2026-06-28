#!/usr/bin/env python3
"""
Transcribe Melody 2023-04 using faster-whisper.
All output to stdout (captured by process monitor).
Final transcript -> /tmp/melody_transcript.txt
"""
import sys, os, time
from faster_whisper import WhisperModel

audio_path = "/tmp/melody2023.webm"
output_path = "/tmp/melody_transcript.txt"

# Explicit flush
def log(msg):
    print(msg, flush=True)

log("Loading model...")
model = WhisperModel("base", device="cpu", cpu_threads=4, num_workers=2)
log("Model loaded. Transcribing...")

start_t = time.time()
segments, info = model.transcribe(
    audio_path,
    language="zh",
    beam_size=5,
    vad_filter=True,
)

count = 0
out_lines = []
with open(output_path, "w", encoding="utf-8") as f:
    f.write(f"# Melody 2023-04 | Language: {info.language} (p={info.language_probability:.2f}) | Duration: {info.duration:.1f}s\n\n")
    for seg in segments:
        line = f"[{seg.start:.1f}s -> {seg.end:.1f}s] {seg.text.strip()}"
        out_lines.append(line)
        f.write(line + "\n")
        count += 1
        if count % 20 == 0:
            elapsed = time.time() - start_t
            pct = seg.end / info.duration * 100 if info.duration else 0
            log(f"Progress: {pct:.0f}% ({count} segments, {elapsed:.0f}s elapsed)")

elapsed = time.time() - start_t
log(f"DONE in {elapsed:.0f}s. Wrote {count} segments to {output_path}")

# Output first 5 and last 3 lines as preview
log("--- PREVIEW (first 5) ---")
for l in out_lines[:5]:
    log(l)
if len(out_lines) > 8:
    log("...")
    log("--- PREVIEW (last 3) ---")
    for l in out_lines[-3:]:
        log(l)
