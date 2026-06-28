#!/usr/bin/env python3
"""
API-based transcription for hong-loke-analysis.
Supports: AssemblyAI (default), OpenAI Whisper (fallback)

Usage:
  export ASSEMBLYAI_API_KEY="your_key"
  python3 api_transcribe.py <audio_file> <output_prefix>

Outputs:
  transcripts/{prefix}_transcript.json  (with timestamps + speaker diarization)
  transcripts/{prefix}_fulltext.txt     (plain text)
"""
import json, os, sys, time, argparse

# Add project root to path
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, SCRIPT_DIR)

TRANSCRIPTS_DIR = os.path.join(PROJECT_DIR, "transcripts")
os.makedirs(TRANSCRIPTS_DIR, exist_ok=True)


def transcribe_assemblyai(audio_path, output_prefix):
    """Transcribe using AssemblyAI (cheapest API at $0.15/hr)."""
    import requests

    api_key = os.environ.get("ASSEMBLYAI_API_KEY")
    if not api_key:
        raise ValueError("ASSEMBLYAI_API_KEY not set")

    headers = {"authorization": api_key}

    # Step 1: Upload
    print("📤 Uploading audio to AssemblyAI...", flush=True)
    with open(audio_path, "rb") as f:
        upload_resp = requests.post(
            "https://api.assemblyai.com/v2/upload",
            headers=headers,
            data=f,
        )
    upload_resp.raise_for_status()
    audio_url = upload_resp.json()["upload_url"]
    print(f"   Upload URL: {audio_url}", flush=True)

    # Step 2: Start transcription
    # Use best model (Universal-2) with speaker diarization
    transcript_request = {
        "audio_url": audio_url,
        "language_code": "zh",  # Chinese — best for Hong's content
        "speaker_labels": True,
        "punctuate": True,
        "format_text": True,
    }

    print("⏳ Starting transcription...", flush=True)
    t0 = time.time()
    resp = requests.post(
        "https://api.assemblyai.com/v2/transcript",
        json=transcript_request,
        headers=headers,
    )
    resp.raise_for_status()
    transcript_id = resp.json()["id"]
    print(f"   Transcript ID: {transcript_id}", flush=True)

    # Step 3: Poll for completion
    polling_endpoint = f"https://api.assemblyai.com/v2/transcript/{transcript_id}"
    while True:
        polling_resp = requests.get(polling_endpoint, headers=headers)
        polling_resp.raise_for_status()
        result = polling_resp.json()
        status = result["status"]

        if status == "completed":
            elapsed = time.time() - t0
            print(f"✅ Transcription done in {elapsed:.0f}s ({elapsed/60:.1f} min)", flush=True)
            break
        elif status == "error":
            raise RuntimeError(f"AssemblyAI error: {result.get('error', 'unknown')}")
        else:
            # Show progress (status = queued | processing)
            duration = result.get("audio_duration", 0)
            if duration:
                progress = f" ({duration}s audio)"
            else:
                progress = ""
            print(f"   Status: {status}{progress}", flush=True)
            time.sleep(5)

    # Step 4: Get sentences/words with timestamps
    # Also fetch paragraphs for better readability
    paragraphs_resp = requests.get(
        f"{polling_endpoint}/paragraphs",
        headers=headers,
    )
    paragraphs_resp.raise_for_status()
    paragraphs_data = paragraphs_resp.json()

    # Build structured output
    segments = []
    full_text_parts = []

    for para in paragraphs_data.get("paragraphs", []):
        segments.append({
            "start": para["start"],
            "end": para["end"],
            "text": para["text"],
            "speaker": para.get("speaker", "Unknown"),
        })
        if para.get("speaker"):
            full_text_parts.append(f"[{para['speaker']}] {para['text']}")
        else:
            full_text_parts.append(para["text"])

    # Also fetch sentences for word-level detail
    sentences_resp = requests.get(
        f"{polling_endpoint}/sentences",
        headers=headers,
    )
    sentences_resp.raise_for_status()
    sentences_data = sentences_resp.json()

    # Save JSON
    output = {
        "audio_file": audio_path,
        "duration_seconds": result.get("audio_duration", 0),
        "language": result.get("language_code", "zh"),
        "service": "assemblyai",
        "model": "universal-2",
        "speaker_labels": True,
        "transcript_id": transcript_id,
        "total_segments": len(segments),
        "total_sentences": len(sentences_data.get("sentences", [])),
        "segments": segments,
        "sentences": sentences_data.get("sentences", []),
        "transcription_time_seconds": round(time.time() - t0, 1),
    }

    json_path = os.path.join(TRANSCRIPTS_DIR, f"{output_prefix}_transcript.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"✅ JSON: {json_path} ({os.path.getsize(json_path)/1024:.0f} KB)", flush=True)

    text_path = os.path.join(TRANSCRIPTS_DIR, f"{output_prefix}_fulltext.txt")
    with open(text_path, "w", encoding="utf-8") as f:
        f.write("\n".join(full_text_parts))
    print(f"✅ TXT:  {text_path} ({os.path.getsize(text_path)/1024:.0f} KB)", flush=True)

    return json_path, text_path


def transcribe_whisper_api(audio_path, output_prefix):
    """Transcribe using OpenAI Whisper API ($0.36/hr)."""
    import requests

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY not set")

    print("🎤 Sending to OpenAI Whisper API...", flush=True)
    t0 = time.time()

    with open(audio_path, "rb") as f:
        resp = requests.post(
            "https://api.openai.com/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {api_key}"},
            files={"file": f},
            data={
                "model": "whisper-1",
                "language": "zh",
                "response_format": "verbose_json",
                "timestamp_granularities": ["segment"],
            },
        )
    resp.raise_for_status()
    result = resp.json()
    elapsed = time.time() - t0

    print(f"✅ Transcription done in {elapsed:.0f}s ({elapsed/60:.1f} min)", flush=True)

    segments = []
    full_text_parts = []

    for seg in result.get("segments", []):
        segments.append({
            "start": round(seg["start"], 3),
            "end": round(seg["end"], 3),
            "text": seg["text"].strip(),
        })
        full_text_parts.append(seg["text"].strip())

    output = {
        "audio_file": audio_path,
        "duration_seconds": result.get("duration", 0),
        "language": "zh",
        "service": "openai-whisper",
        "model": "whisper-1",
        "total_segments": len(segments),
        "segments": segments,
        "transcription_time_seconds": round(elapsed, 1),
    }

    json_path = os.path.join(TRANSCRIPTS_DIR, f"{output_prefix}_transcript.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"✅ JSON: {json_path}", flush=True)

    text_path = os.path.join(TRANSCRIPTS_DIR, f"{output_prefix}_fulltext.txt")
    with open(text_path, "w", encoding="utf-8") as f:
        f.write("\n".join(full_text_parts))
    print(f"✅ TXT:  {text_path}", flush=True)

    return json_path, text_path


def main():
    parser = argparse.ArgumentParser(description="API transcription")
    parser.add_argument("audio_file", help="Path to audio file")
    parser.add_argument("output_prefix", help="Output prefix (e.g. ep050)")
    parser.add_argument("--service", choices=["assemblyai", "whisper"],
                        default="assemblyai",
                        help="Transcription service (default: assemblyai)")
    args = parser.parse_args()

    audio_path = os.path.abspath(args.audio_file)
    if not os.path.exists(audio_path):
        print(f"ERROR: File not found: {audio_path}")
        sys.exit(1)

    audio_size = os.path.getsize(audio_path) / (1024 * 1024)
    print(f"🎯 Input: {audio_path} ({audio_size:.1f} MB)", flush=True)
    print(f"🔧 Service: {args.service}", flush=True)
    print()

    if args.service == "assemblyai":
        transcribe_assemblyai(audio_path, args.output_prefix)
    else:
        transcribe_whisper_api(audio_path, args.output_prefix)


if __name__ == "__main__":
    main()
