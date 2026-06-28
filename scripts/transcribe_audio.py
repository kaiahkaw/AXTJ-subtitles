#!/usr/bin/env python3
"""
Transcribe audio files using faster-whisper medium model.
Usage: python3 transcribe_audio.py <audio_file> [output_prefix]

Saves:
  - {output_prefix}_transcript.json  (full segments with timestamps)
  - {output_prefix}_fulltext.txt     (plain text)
Defaults output_prefix to basename of audio file without extension.
"""

import json
import os
import sys
import time

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 transcribe_audio.py <audio_file> [output_prefix]", flush=True)
        sys.exit(1)

    audio_path = os.path.abspath(sys.argv[1])
    if not os.path.exists(audio_path):
        print(f"ERROR: File not found: {audio_path}", flush=True)
        sys.exit(1)

    # Determine output prefix
    if len(sys.argv) >= 3:
        output_prefix = sys.argv[2]
    else:
        basename = os.path.splitext(os.path.basename(audio_path))[0]
        output_prefix = basename

    # Ensure output goes to transcripts/ directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(script_dir)
    transcripts_dir = os.path.join(project_dir, "transcripts")
    os.makedirs(transcripts_dir, exist_ok=True)

    json_path = os.path.join(transcripts_dir, f"{output_prefix}_transcript.json")
    text_path = os.path.join(transcripts_dir, f"{output_prefix}_fulltext.txt")

    audio_size_mb = os.path.getsize(audio_path) / (1024 * 1024)
    print(f"🎯 Input: {audio_path} ({audio_size_mb:.1f} MB)", flush=True)
    print(f"📝 Output JSON: {json_path}", flush=True)
    print(f"📝 Output TXT:  {text_path}", flush=True)

    print("\n⏳ Loading faster-whisper medium model...", flush=True)
    t0 = time.time()
    from faster_whisper import WhisperModel
    model = WhisperModel("medium", device="cpu", cpu_threads=4, num_workers=2)
    print(f"✅ Model loaded in {time.time()-t0:.1f}s", flush=True)

    print(f"\n🎤 Transcribing...", flush=True)
    t0 = time.time()

    segments, info = model.transcribe(
        audio_path,
        beam_size=5,
        best_of=5,
        temperature=0.0,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=500),
        language="zh",
    )

    print(f"\n🔍 Detected language: {info.language} (probability: {info.language_probability:.2f})", flush=True)
    print(f"⏱️  Audio duration: {info.duration:.0f}s = {info.duration/60:.1f} min", flush=True)

    # Collect all segments
    all_segments = []
    full_text_parts = []

    seg_count = 0
    report_time = time.time()
    for seg in segments:
        seg_dict = {
            "start": round(seg.start, 3),
            "end": round(seg.end, 3),
            "text": seg.text.strip(),
        }
        all_segments.append(seg_dict)
        full_text_parts.append(seg.text.strip())
        seg_count += 1

        # Report progress every 200 segments OR every 30 seconds
        now = time.time()
        if seg_count % 200 == 0 or (now - report_time) > 25:
            elapsed = now - t0
            progress_pct = min(100, (seg.end / info.duration) * 100) if info.duration else 0
            speed = seg.end / elapsed if elapsed > 0 else 0
            print(f"   {seg_count} segs, {progress_pct:.0f}% @ {speed:.1f}x, {elapsed:.0f}s elapsed", flush=True)
            report_time = now

    elapsed = time.time() - t0
    print(f"\n✅ Transcription complete! {seg_count} segments in {elapsed:.0f}s ({elapsed/60:.1f} min)", flush=True)
    print(f"   Speed: {info.duration/elapsed:.1f}x realtime", flush=True)

    # Write JSON
    output = {
        "audio_file": audio_path,
        "duration_seconds": info.duration,
        "language": info.language,
        "language_probability": info.language_probability,
        "segments": all_segments,
        "total_segments": seg_count,
        "transcription_time_seconds": round(elapsed, 1),
    }
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"✅ JSON saved: {json_path} ({os.path.getsize(json_path)/1024:.0f} KB)", flush=True)

    # Write full text
    full_text = "\n".join(full_text_parts)
    with open(text_path, "w", encoding="utf-8") as f:
        f.write(full_text)
    print(f"✅ Text saved: {text_path} ({os.path.getsize(text_path)/1024:.0f} KB)", flush=True)

    # Print sample
    print(f"\n📋 Sample (first 5 segments):", flush=True)
    for s in all_segments[:5]:
        print(f"   [{s['start']:.1f}s - {s['end']:.1f}s] {s['text'][:100]}", flush=True)

    return json_path, text_path

if __name__ == "__main__":
    main()
