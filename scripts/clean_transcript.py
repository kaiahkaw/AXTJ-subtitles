#!/usr/bin/env python3
"""
LLM cleanup of transcripts using knowledge base.
Fixes: names, Malay terms, place names, domain terminology.

Usage:
  python3 clean_transcript.py <transcript_json> [--prefix epXXX]

Reads: scripts/knowledge_base.yaml
Updates knowledge_base with LLM-suggested additions.
"""
import json, os, sys, yaml, re
from pathlib import Path

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
KB_PATH = os.path.join(SCRIPT_DIR, "knowledge_base.yaml")

# Load knowledge base
with open(KB_PATH, "r", encoding="utf-8") as f:
    KB = yaml.safe_load(f)


def build_correction_prompt(full_text):
    """Build a system prompt with all known corrections."""
    # Build person name corrections
    name_corrections = []
    for name, info in KB.get("person_names", {}).items():
        for alias in info.get("aliases", []):
            name_corrections.append(f"  {alias} → {name}")

    term_corrections = []
    for term, meaning in KB.get("legal_terms", {}).items():
        term_corrections.append(f"  {term} = {meaning}")

    phrase_list = KB.get("common_phrases", [])
    phrases = "\n".join(f"  {p}" for p in phrase_list)

    prompt = f"""你是一个语音转文字稿的审查专家。你的任务是将一段中文转录稿进行以下修正：

## 1. 人名修正
请使用正确的名称：
{chr(10).join(name_corrections)}

## 2. 法律/政治术语
{chr(10).join(term_corrections)}

## 3. 常见习惯表述
{phrases}

## 要求
- 保持原文意思不变
- 只修正人名/地名/术语，不要改句子结构
- 保留时间戳格式 [00:00.0]
- 保留说话人标记 [Speaker_A] 等
- 如果原文已经是正确的，保留不变
- 如果发现新的人名/术语错误没有在上面的列表中，请修正并在修正后添加一行标记：--NEW_CORRECTION: 错误写法→正确写法--
- 输出格式：只输出修正后的全文，不要额外说明

以下是需要修正的转录稿：
"""
    return prompt


def extract_new_corrections(cleaned_text):
    """Extract --NEW_CORRECTION markers for knowledge base updates."""
    new_corrections = []
    for line in cleaned_text.split("\n"):
        m = re.match(r'^--NEW_CORRECTION:\s*(.+?)→(.+)--', line)
        if m:
            new_corrections.append((m.group(1).strip(), m.group(2).strip()))
    return new_corrections


def strip_new_correction_markers(cleaned_text):
    """Remove the markers from the final output."""
    lines = [l for l in cleaned_text.split("\n")
             if not l.startswith("--NEW_CORRECTION")]
    return "\n".join(lines)


def update_knowledge_base(new_corrections, source_video):
    """Add new corrections to knowledge_base.yaml."""
    if not new_corrections:
        return

    updated = False
    for wrong, correct in new_corrections:
        # Check if it's a person name
        for name, info in KB.get("person_names", {}).items():
            if name == correct:
                if wrong not in info["aliases"]:
                    info["aliases"].append(wrong)
                    updated = True
                    print(f"📚 Added to KB: {wrong} → {correct}")
                break
        else:
            # Could be a legal term or new name
            # Add to person_names as new entry
            if "person_names" not in KB:
                KB["person_names"] = {}
            if correct not in KB["person_names"]:
                KB["person_names"][correct] = {
                    "aliases": [wrong],
                    "description": "(auto-detected from transcript)",
                    "source": source_video,
                }
                updated = True
                print(f"📚 New KB entry: {wrong} → {correct}")

    if updated:
        KB["version"] = KB.get("version", 1) + 1
        KB["last_updated"] = __import__("datetime").datetime.now().isoformat()
        with open(KB_PATH, "w", encoding="utf-8") as f:
            yaml.dump(KB, f, allow_unicode=True, default_flow_style=False,
                     sort_keys=False)
        print(f"✅ Knowledge base updated to v{KB['version']}")


def clean_via_llm_api(full_text, source_prefix, use_hermes_provider=True):
    """Send to Hermes/openrouter provider for cleanup."""
    import requests

    prompt = build_correction_prompt(full_text)
    api_key = os.environ.get("OPENCODE_API_KEY") or os.environ.get("OPENROUTER_API_KEY")
    base_url = os.environ.get("LLM_BASE_URL", "https://opencode.ai/zen/go/v1")
    model = os.environ.get("LLM_CLEANUP_MODEL", "deepseek-v4-flash")

    if not api_key:
        # Fall back to the Hermes local model via Ollama
        base_url = "http://127.0.0.1:11434/v1"
        model = "qwen3:4b"

    print(f"🧹 Cleaning via LLM ({model})...", flush=True)

    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a transcript correction expert. Output only the corrected transcript."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.1,
        "max_tokens": 32000,
    }

    resp = requests.post(
        f"{base_url}/chat/completions",
        headers=headers,
        json=payload,
        timeout=300,
    )
    resp.raise_for_status()
    result = resp.json()

    cleaned = result["choices"][0]["message"]["content"]

    # Extract new corrections
    new_corrections = extract_new_corrections(cleaned)
    if new_corrections:
        update_knowledge_base(new_corrections, source_prefix)

    # Strip markers from final output
    cleaned = strip_new_correction_markers(cleaned)

    return cleaned


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Clean transcript with LLM")
    parser.add_argument("transcript_json", help="Path to transcript JSON file")
    parser.add_argument("--prefix", help="Video prefix (e.g. ep050)")
    args = parser.parse_args()

    if not args.prefix:
        # Try to extract from filename
        base = os.path.basename(args.transcript_json)
        args.prefix = base.replace("_transcript.json", "").replace("_fulltext.txt", "")

    # Load the full text
    json_path = args.transcript_json
    if json_path.endswith(".json"):
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if "segments" in data:
            full_text = "\n".join(
                s.get("text", "") for s in data["segments"]
            )
        else:
            full_text = data.get("text", "")
    else:
        # Plain text file
        with open(json_path, "r", encoding="utf-8") as f:
            full_text = f.read()

    print(f"📄 Input: {len(full_text)} chars", flush=True)

    # Clean
    cleaned = clean_via_llm_api(full_text, args.prefix)

    # Write cleaned version
    cleaned_path = json_path.replace("_transcript.json", "_cleaned.txt") \
                            .replace("_fulltext.txt", "_cleaned.txt")
    with open(cleaned_path, "w", encoding="utf-8") as f:
        f.write(cleaned)

    # Also save cleaned JSON with corrections
    if json_path.endswith(".json"):
        data["cleaning_model"] = "deepseek-v4-flash"
        data["cleaning_kb_version"] = KB.get("version", 1)
        cleaned_json_path = json_path.replace("_transcript.json", "_cleaned.json")
        with open(cleaned_json_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"✅ Cleaned: {cleaned_path} ({len(cleaned)} chars)", flush=True)

    # Report new corrections
    if args.prefix:
        with open(KB_PATH, "r", encoding="utf-8") as f:
            kb = yaml.safe_load(f)
        person_count = len(kb.get("person_names", {}))
        term_count = len(kb.get("legal_terms", {}))
        print(f"📊 KB stats: {person_count} persons, {term_count} terms",
              flush=True)

    return cleaned_path


if __name__ == "__main__":
    main()
