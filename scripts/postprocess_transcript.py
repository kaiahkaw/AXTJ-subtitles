#!/usr/bin/env python3
"""
Post-process Whisper transcripts for Hong Weixiang / Loke Siew Fook research.
Corrections, segmentation, and tone analysis.

Usage:
  python3 postprocess_transcript.py /tmp/ep021_transcript.json [--output /tmp/ep021_processed.md]
"""

import json
import re
import sys
import argparse
from pathlib import Path

# ─── Domain Correction Map ───────────────────────────────────────────────
# Whisper consistently mangles certain Malaysian Chinese names/terms
CORRECTIONS = {
    # Loke Siew Fook variants (Whisper hears wrong characters)
    "陆赵府": "陆兆福",
    "陸趙府": "陸兆福",
    "陆造福": "陆兆福",
    "陸造福": "陸兆福",
    "入招服": "陆兆福",
    "入招服": "陸兆福",
    "入赵服": "陆兆福",
    "入趙服": "陸兆福",
    "绿兆福": "陆兆福",
    "绿赵府": "陆兆福",
    "綠兆福": "陸兆福",
    "綠趙府": "陸兆福",
    "陆sir": "陆兆福",
    "陆SIR": "陆兆福",
    "陆先生": "陆兆福",
    "鲁兆福": "陆兆福",
    "魯兆福": "陸兆福",
    
    # Lim Guan Eng variants
    "林神": "林冠英（林神）",  # keeping derogatory term visible with correction
    
    # Wee Ka Siong variants
    "未加想": "魏家祥",
    "魏家想": "魏家祥",
    "魏家翔": "魏家祥",
    
    # Other terms
    "火箭": "火箭（行动党）",
    "行動檔": "行動黨",
    "反弹会": "反贪会",
    "反彈會": "反貪會",
    "西瓜姑妈": "西华古玛",
    "西瓜姑媽": "西華古瑪",
    "部长": "部长",
    "经济长": "经济部长",
    "商务长": "商务部长",
    "上路长": "部长",  # Whisper corruption of 部长
    "上路長": "部長",
    
    # Party/org names
    "马华": "马华（MCA）",
    "馬華": "馬華（MCA）",
}

# ─── Tone Indicators ────────────────────────────────────────────────────
# Phrases suggesting negative/accusatory tone toward Loke
NEGATIVE_PATTERNS = [
    r"擺官威", r"摆官威",
    r"嗆聲", r"呛声",
    r"無能", r"无能",
    r"甩鍋", r"甩锅",
    r"鳥話", r"鸟话",
    r"後門送禮", r"后门送礼",
    r"朋黨", r"朋党",
    r"認不當", r"认不当",
    r"公器私用",
    r"酸民回應", r"酸民",
    r"逃避",
    r"假號", r"假号",
    r"睡低姿態", r"睡低姿态",
    r"迫使.*道歉",
    r"案件進展", r"案件进展",
]

# Phrases suggesting neutral/positive or balanced tone
BALANCED_PATTERNS = [
    r"都有錯誤", r"都有错误",
    r"不恰當", r"不恰当",
    r"兩邊都有", r"两边都有",
    r"不可協調", r"不可协调",
    r"最高領袖", r"最高领袖",
    r"總秘書", r"总秘书",
    r"交通部長", r"交通部长",
]


def load_transcript(path):
    """Load faster-whisper JSON output."""
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Handle both array format and object format
    if isinstance(data, list):
        return data
    elif isinstance(data, dict) and 'segments' in data:
        return data['segments']
    else:
        raise ValueError(f"Unknown transcript format in {path}")


def apply_corrections(text):
    """Apply domain corrections to Whisper-transcribed text."""
    for wrong, correct in sorted(CORRECTIONS.items(), key=lambda x: -len(x[0])):
        text = text.replace(wrong, correct)
    return text


def detect_tone(text):
    """Tag a segment's tone toward Loke Siew Fook."""
    text_lower = text.lower()
    
    # Check for negative patterns
    for pat in NEGATIVE_PATTERNS:
        if re.search(pat, text_lower):
            return "🔴 NEGATIVE/ACCUSATORY"
    
    # Check for balanced/neutral patterns
    for pat in BALANCED_PATTERNS:
        if re.search(pat, text_lower):
            return "🟡 BALANCED/ANALYTICAL"
    
    # Check if Loke is mentioned at all
    if any(name in text for name in ["陆兆福", "陸兆福", "陆赵府", "陆造福", "入招服", "Loke"]):
        return "⚪ NEUTRAL MENTION"
    
    return None


def format_timestamp(seconds):
    """Convert seconds to HH:MM:SS."""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def process_transcript(segments, title="Untitled"):
    """Process segments and produce markdown output."""
    lines = []
    lines.append(f"# {title}")
    lines.append(f"")
    lines.append(f"**Segments:** {len(segments)} | **Duration:** {format_timestamp(segments[-1]['end'] if 'end' in segments[-1] else segments[-1].get('end', 0))}")
    lines.append(f"")
    
    loke_mentions = []
    tone_summary = {"🔴 NEGATIVE/ACCUSATORY": 0, "🟡 BALANCED/ANALYTICAL": 0, "⚪ NEUTRAL MENTION": 0}
    
    for i, seg in enumerate(segments):
        text = seg.get('text', seg.get('content', '')).strip()
        if not text:
            continue
        
        # Apply corrections
        original = text
        corrected = apply_corrections(text)
        
        start = seg.get('start', 0) if isinstance(seg.get('start'), (int, float)) else 0
        end = seg.get('end', 0) if isinstance(seg.get('end'), (int, float)) else 0
        
        # Detect tone if Loke-related
        tone = detect_tone(corrected)
        
        # Format: [TIMESTAMP] TEXT
        ts = f"[{format_timestamp(start)} -> {format_timestamp(end)}]"
        
        if corrected != original:
            # Show changes if corrections were applied
            changes = []
            for w, c in sorted(CORRECTIONS.items(), key=lambda x: -len(x[0])):
                if w in original:
                    changes.append(f"{w}→{c}")
            change_note = f"  ⚠️ Corrections: {'; '.join(changes)}"
        else:
            change_note = ""
        
        line = f"{ts} {corrected}"
        if tone:
            line = f"{tone} {line}"
            loke_mentions.append({
                'timestamp': ts,
                'text': corrected,
                'tone': tone,
                'corrections': change_note.strip('⚠️ ').strip()
            })
            tone_summary[tone] = tone_summary.get(tone, 0) + 1
        
        lines.append(line)
        if change_note:
            lines.append(f"  {change_note}")
    
    # ─── Summary Section ──────────────────────────────────────────
    lines.append("")
    lines.append("---")
    lines.append(f"## Summary")
    lines.append(f"")
    lines.append(f"**Total segments:** {len(segments)}")
    lines.append(f"**Loke-related segments:** {len(loke_mentions)}")
    lines.append(f"")
    lines.append(f"### Tone Breakdown")
    lines.append(f"")
    for tone, count in sorted(tone_summary.items()):
        pct = count / len(loke_mentions) * 100 if loke_mentions else 0
        bars = "█" * int(pct / 5) + "░" * (20 - int(pct / 5))
        lines.append(f"- {tone}: {count} ({pct:.0f}%) {bars}")
    lines.append(f"")
    
    if loke_mentions:
        lines.append(f"### All Loke Mentions")
        lines.append(f"")
        for m in loke_mentions:
            lines.append(f"- {m['timestamp']} {m['tone']}")
            lines.append(f"  > {m['text'][:150]}")
            if m['corrections']:
                lines.append(f"  > ⚠️ {m['corrections']}")
        lines.append(f"")
    
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Post-process Whisper transcripts for Loke research")
    parser.add_argument("input", help="Path to transcript JSON (e.g., /tmp/ep021_transcript.json)")
    parser.add_argument("--output", "-o", help="Output path for processed markdown")
    parser.add_argument("--title", default="Transcription", help="Title for the document")
    args = parser.parse_args()
    
    segments = load_transcript(args.input)
    output = process_transcript(segments, title=args.title)
    
    if args.output:
        Path(args.output).write_text(output, encoding='utf-8')
        print(f"Written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()
