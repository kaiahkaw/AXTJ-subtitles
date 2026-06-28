#!/usr/bin/env python3
"""
YouTube channel monitor for Hong Weixiang's channel.
Checks RSS feed for new videos and triggers the pipeline.

Cron usage: python3 monitor_youtube.py [--once] [--process-new]

Config: scripts/youtube_monitor.json (auto-created)
State:  scripts/youtube_last_video.txt (last processed video ID)

Output: Returns info on new videos found (for cron delivery)
"""
import json, os, sys, re, time, subprocess
from pathlib import Path
import xml.etree.ElementTree as ET

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)

# Hong Weixiang's YouTube channel
CHANNEL_ID = "UCbSGQKfSze6WSus3BOoB10A"
RSS_URL = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"

STATE_FILE = os.path.join(SCRIPT_DIR, "youtube_last_video.txt")
PROCESSED_LOG = os.path.join(SCRIPT_DIR, "youtube_processed.txt")


def get_last_video_id():
    """Get the last processed video ID."""
    try:
        with open(STATE_FILE, "r") as f:
            return f.read().strip()
    except (FileNotFoundError, ValueError):
        return ""


def get_processed_ids():
    """Get set of all processed video IDs."""
    try:
        with open(PROCESSED_LOG, "r") as f:
            return set(line.strip() for line in f if line.strip())
    except FileNotFoundError:
        return set()


def mark_processed(video_id):
    """Mark a video as processed."""
    with open(PROCESSED_LOG, "a") as f:
        f.write(f"{video_id}\n")
    # Also update latest
    with open(STATE_FILE, "w") as f:
        f.write(video_id)


def fetch_rss():
    """Fetch YouTube RSS feed for the channel."""
    import urllib.request
    
    req = urllib.request.Request(RSS_URL)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")


def parse_feed(xml_data):
    """Parse RSS feed to extract video entries."""
    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "yt": "http://www.youtube.com/xml/schemas/2015",
    }
    root = ET.fromstring(xml_data)
    
    videos = []
    for entry in root.findall("atom:entry", ns):
        video_id = entry.find("yt:videoId", ns)
        title = entry.find("atom:title", ns)
        published = entry.find("atom:published", ns)
        link = entry.find("atom:link", ns)
        
        vid = video_id.text if video_id is not None else ""
        videos.append({
            "id": vid,
            "title": title.text if title is not None else "Unknown",
            "published": published.text if published is not None else "",
            "url": f"https://youtube.com/watch?v={vid}",
        })
    
    return videos


def is_livestream(video_title, video_id):
    """Check if a video is likely a livestream (we process these)."""
    # Livestreams often have specific patterns
    livestream_indicators = ["直播", "live", "livestream", "stream"]
    title_lower = video_title.lower()
    for indicator in livestream_indicators:
        if indicator in title_lower:
            return True
    # Most of his content is live-adjacent, so default True
    return True


def trigger_pipeline(video):
    """Trigger the full pipeline for a new video."""
    print(f"\n🚀 Triggering pipeline for: {video['title']}", flush=True)
    pipeline_script = os.path.join(SCRIPT_DIR, "new_video_pipeline.py")
    
    # Check if AssemblyAI key is set
    if not os.environ.get("ASSEMBLYAI_API_KEY") and not os.environ.get("OPENAI_API_KEY"):
        print("⚠️  No API key set. Pipeline configured but needs API key.", flush=True)
        print("   Set ASSEMBLYAI_API_KEY or OPENAI_API_KEY in environment.", flush=True)
        return False
    
    try:
        result = subprocess.run(
            [sys.executable, pipeline_script, video["url"]],
            capture_output=False, text=True,
            timeout=3600,  # 1 hour timeout
            cwd=PROJECT_DIR,
        )
        success = result.returncode == 0
        if success:
            print(f"✅ Pipeline completed for {video['id']}", flush=True)
        else:
            print(f"❌ Pipeline failed (exit={result.returncode})", flush=True)
        return success
    except subprocess.TimeoutExpired:
        print(f"⏰ Pipeline timed out for {video['id']}", flush=True)
        return False
    except Exception as e:
        print(f"❌ Pipeline error: {e}", flush=True)
        return False


def extract_episode_number(title):
    """Try to extract episode number from title."""
    patterns = [
        r'[Ee][Pp]\s*(\d+)',
        r'第(\d+)集',
        r'#(\d+)',
        r'(\d+)\.\s',
    ]
    for pat in patterns:
        m = re.search(pat, title)
        if m:
            return int(m.group(1))
    return None


def main():
    import argparse
    parser = argparse.ArgumentParser(description="YouTube monitor for Hong's channel")
    parser.add_argument("--once", action="store_true",
                        help="Check once and report new videos (for cron)")
    parser.add_argument("--process-new", action="store_true",
                        help="Also trigger pipeline for new videos")
    parser.add_argument("--show-feed", action="store_true",
                        help="Show feed entries without processing")
    args = parser.parse_args()

    try:
        xml_data = fetch_rss()
    except Exception as e:
        print(f"❌ RSS fetch failed: {e}", flush=True)
        sys.exit(1)

    videos = parse_feed(xml_data)

    if args.show_feed:
        print(f"\n📡 YouTube Feed — {CHANNEL_ID}", flush=True)
        for v in videos:
            ep = extract_episode_number(v["title"])
            ep_str = f" (EP{ep})" if ep else ""
            print(f"  🎬 {v['title'][:60]} {ep_str}")
            print(f"     {v['url']}  |  {v['published'][:10]}", flush=True)
        return

    last_id = get_last_video_id()
    processed = get_processed_ids()
    new_videos = [v for v in videos if v["id"] not in processed and v["id"] != last_id]

    if new_videos:
        newest = new_videos[0]  # RSS is newest first
        print(f"📢 发现新影片! {newest['title']}", flush=True)
        print(f"   URL: {newest['url']}", flush=True)
        print(f"   发布: {newest['published'][:16]}", flush=True)

        ep = extract_episode_number(newest["title"])
        if ep:
            print(f"   集数: EP{ep}", flush=True)

        if is_livestream(newest["title"], newest["id"]):
            print(f"   Type: Live/Stream", flush=True)
        else:
            print(f"   Type: Regular upload", flush=True)

        print(f"\n   其余新视频: {len(new_videos)-1} 个", flush=True)

        if args.process_new:
            success = trigger_pipeline(newest)
            if success:
                mark_processed(newest["id"])
                print(f"✅ 已标记 {newest['id']} 为已处理", flush=True)
            else:
                print(f"⚠️ Pipeline 失败，视频未标记为已处理", flush=True)
        else:
            print(f"\n💡 使用 --process-new 自动处理新视频", flush=True)
    else:
        print(f"📭 No new videos since last check.", flush=True)


if __name__ == "__main__":
    main()
