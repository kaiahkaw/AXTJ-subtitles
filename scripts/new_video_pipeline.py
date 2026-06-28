#!/usr/bin/env python3
"""
Master pipeline: New video → download → transcribe → clean → git branch/PR

Usage:
  export ASSEMBLYAI_API_KEY=***
  python3 new_video_pipeline.py <youtube_url> [--prefix epXXX] [--dry-run]

This script:
  1. Downloads audio from YouTube via yt-dlp
  2. Transcribes via API (AssemblyAI or Whisper)
  3. Cleans transcript using LLM + knowledge base
  4. Creates git branch and pushes to GitHub
"""
import json, os, sys, subprocess, argparse, tempfile, shutil
from pathlib import Path

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
TRANSCRIPTS_DIR = os.path.join(PROJECT_DIR, "transcripts")
VIDEOS_DIR = os.path.join(PROJECT_DIR, "videos", "self-produced")
os.makedirs(TRANSCRIPTS_DIR, exist_ok=True)
os.makedirs(VIDEOS_DIR, exist_ok=True)


def run_cmd(cmd, desc=""):
    """Run a command and stream output."""
    if desc:
        print(f"\n{'='*60}", flush=True)
        print(f"🔧 {desc}", flush=True)
        print(f"   $ {' '.join(cmd)}", flush=True)
        print(f"{'='*60}", flush=True)

    result = subprocess.run(cmd, capture_output=False, text=True)
    if result.returncode != 0:
        print(f"❌ Command failed (exit={result.returncode})", flush=True)
        sys.exit(result.returncode)
    return result


def get_video_info(youtube_url):
    """Get video metadata from yt-dlp."""
    result = subprocess.run(
        ["yt-dlp", "--print", "%(title)s", "--print", "%(id)s",
         "--print", "%(duration)s", "--print", "%(upload_date)s",
         youtube_url],
        capture_output=True, text=True, timeout=30,
    )
    if result.returncode != 0:
        print(f"❌ yt-dlp failed: {result.stderr}")
        sys.exit(1)

    lines = result.stdout.strip().split("\n")
    info = {
        "title": lines[0] if len(lines) > 0 else "unknown",
        "id": lines[1] if len(lines) > 1 else "unknown",
        "duration_seconds": int(lines[2]) if len(lines) > 2 else 0,
        "upload_date": lines[3] if len(lines) > 3 else "unknown",
    }
    info["duration_min"] = round(info["duration_seconds"] / 60, 1)
    info["duration_hours"] = round(info["duration_seconds"] / 3600, 2)
    return info


def download_audio(youtube_url, output_template=None):
    """Download audio using yt-dlp."""
    if output_template is None:
        output_template = os.path.join(VIDEOS_DIR, "%(id)s.%(ext)s")

    cmd = [
        "yt-dlp",
        "-x", "--audio-format", "mp3",
        "--audio-quality", "0",  # best quality
        "-o", output_template,
        youtube_url,
    ]
    run_cmd(cmd, "Downloading audio")
    return output_template.replace("%(id)s.%(ext)s", "*.mp3")


def find_downloaded_file(video_id):
    """Find the downloaded mp3 file."""
    pattern = os.path.join(VIDEOS_DIR, f"{video_id}.*")
    import glob
    files = glob.glob(pattern)
    if not files:
        # Try the youtube ID directly
        files = glob.glob(os.path.join(VIDEOS_DIR, f"{video_id}.mp3"))
    if files:
        return files[0]
    # Check with yt-dlp naming
    files = sorted(Path(VIDEOS_DIR).glob("*.mp3"), key=os.path.getmtime, reverse=True)
    if files:
        return str(files[0])
    return None


def transcribe(audio_path, prefix, service="assemblyai"):
    """Run API transcription."""
    api_script = os.path.join(SCRIPT_DIR, "api_transcribe.py")
    cmd = [sys.executable, api_script, audio_path, prefix, "--service", service]
    run_cmd(cmd, f"Transcribing via {service}")

    # Find output files
    json_path = os.path.join(TRANSCRIPTS_DIR, f"{prefix}_transcript.json")
    text_path = os.path.join(TRANSCRIPTS_DIR, f"{prefix}_fulltext.txt")
    return json_path, text_path


def clean(transcript_json, prefix):
    """Run LLM cleanup."""
    clean_script = os.path.join(SCRIPT_DIR, "clean_transcript.py")
    cmd = [sys.executable, clean_script, transcript_json, "--prefix", prefix]
    run_cmd(cmd, "Cleaning transcript with LLM")

    cleaned_path = transcript_json.replace("_transcript.json", "_cleaned.txt")
    return cleaned_path


def git_flow(prefix, title):
    """Run git branch/PR flow."""
    git_script = os.path.join(SCRIPT_DIR, "git_flow.sh")
    cmd = ["bash", git_script, prefix, title]
    run_cmd(cmd, "Git branch/PR workflow")


def auto_prefix(video_info):
    """Auto-generate a prefix from video info."""
    title = video_info["title"].replace(" ", "_")
    # Limit length
    title = title[:50]
    # Extract ep number if present
    import re
    ep_match = re.search(r'[Ee][Pp]\s*(\d+)', title)
    if ep_match:
        return f"ep{ep_match.group(1)}"
    # Use video ID as fallback
    return video_info["id"]


def main():
    parser = argparse.ArgumentParser(description="Full transcription pipeline")
    parser.add_argument("youtube_url", help="YouTube video URL")
    parser.add_argument("--prefix", help="Output prefix (auto-generated if omitted)")
    parser.add_argument("--service", choices=["assemblyai", "whisper"],
                        default="assemblyai",
                        help="Transcription service")
    parser.add_argument("--skip-download", action="store_true",
                        help="Skip download (use existing audio)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Show what would be done without doing it")
    args = parser.parse_args()

    print(f"""
╔══════════════════════════════════════════════╗
║    🎬 洪伟翔视频转写流水线                      ║
╚══════════════════════════════════════════════╝
""")

    # Step 1: Get video info
    print("📡 Fetching video info...", flush=True)
    info = get_video_info(args.youtube_url)
    print(f"   Title: {info['title']}", flush=True)
    print(f"   ID:    {info['id']}", flush=True)
    print(f"   Dur:   {info['duration_min']} min ({info['duration_hours']} hr)", flush=True)

    if not args.prefix:
        args.prefix = auto_prefix(info)
        print(f"   Prefix: {args.prefix}", flush=True)

    if args.dry_run:
        print("\n🔍 DRY RUN - Would execute:", flush=True)
        print(f"   1. Download audio from {args.youtube_url}", flush=True)
        print(f"   2. Transcribe → transcripts/{args.prefix}_*.json/txt", flush=True)
        print(f"   3. Clean using knowledge_base.yaml", flush=True)
        print(f"   4. Git branch: transcript/{args.prefix}", flush=True)
        print(f"   5. Push + PR to GitHub", flush=True)
        return

    # Step 2: Download audio
    audio_path = None
    if not args.skip_download:
        print(f"\n📥 Downloading audio...", flush=True)
        download_audio(args.youtube_url)
        audio_path = find_downloaded_file(info["id"])
        if not audio_path:
            # Try finding any recently downloaded mp3
            audio_path = find_downloaded_file(None)
        if not audio_path:
            print("❌ Could not find downloaded audio file")
            sys.exit(1)
    else:
        audio_path = args.youtube_url  # assume it's a local file

    print(f"   Audio: {audio_path}", flush=True)

    # Step 3: Transcribe
    json_path, text_path = transcribe(audio_path, args.prefix, args.service)

    # Step 4: Clean
    cleaned_path = clean(json_path, args.prefix)

    # Step 5: Git flow
    title = f"[TRANSCRIBE] {args.prefix} - {info['title'][:60]}"
    git_flow(args.prefix, title)

    # Summary
    duration = info["duration_min"]
    cost_assemblyai = round(duration * 0.0025, 2)   # $0.15/hr
    cost_whisper = round(duration * 0.006, 2)       # $0.36/hr

    print(f"""
╔══════════════════════════════════════════════╗
║    ✅ 流水线完成！                             ║
╚══════════════════════════════════════════════╝

📹 {info['title']}
⏱ {duration} min ({info['duration_hours']} hr)
🏷 Prefix: {args.prefix}
💰 估计成本: ${cost_assemblyai} (AssemblyAI) / ${cost_whisper} (Whisper)

📁 文件:
   JSON:   {json_path}
   TXT:    {text_path}
   清理版: {cleaned_path}
   KB:     scripts/knowledge_base.yaml

🌐 GitHub:
   Branch: transcript/{args.prefix}
   PR:     https://github.com/kaiahkaw/hong-loke-analysis/pulls

🔍 人工审查后 merge → 系统自动学习修正
""")


if __name__ == "__main__":
    main()
