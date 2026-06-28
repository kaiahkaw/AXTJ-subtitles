#!/usr/bin/env python3
"""
Auto-learn from manual corrections on master.
Triggered after PR merge. Compares auto vs final versions
to extract new corrections for knowledge_base.yaml.

Usage: python3 learn_from_merge.py <prefix>

Reads: master version of transcript vs merged changes
Updates: knowledge_base.yaml
"""
import json, os, sys, yaml, re, subprocess
from pathlib import Path

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
KB_PATH = os.path.join(SCRIPT_DIR, "knowledge_base.yaml")


def get_merged_files(prefix):
    """Find transcripts that were just merged."""
    cd = os.path.join(PROJECT_DIR, "transcripts")
    patterns = [
        f"{prefix}_cleaned.txt",    # auto version (what we produced)
        f"{prefix}_fulltext.txt",   # raw full text
        f"{prefix}_transcript.json",
    ]
    return {p: os.path.join(cd, p) for p in patterns if os.path.exists(os.path.join(cd, p))}


def diff_with_git(prefix):
    """Get the diff that was merged for this prefix."""
    try:
        # Get diff from the most recent merge commit
        result = subprocess.run(
            ["git", "diff", "HEAD~1", "HEAD", "--", f"transcripts/{prefix}_*"],
            capture_output=True, text=True, timeout=30,
            cwd=PROJECT_DIR,
        )
        return result.stdout
    except Exception as e:
        print(f"⚠️  Could not get git diff: {e}")
        return ""


def extract_changes_from_diff(diff_text, prefix):
    """Parse diff to extract corrections.
    
    We look for changes in the cleaned.txt files where
    the auto-generated version had wrong names/terms that
    the human reviewer fixed.
    """
    corrections = []
    current_file = None
    
    for line in diff_text.split("\n"):
        # File header
        if line.startswith("diff --git") and "_cleaned.txt" in line:
            current_file = "_cleaned.txt"
        elif line.startswith("diff --git") and "_fulltext.txt" in line:
            current_file = "_fulltext.txt"
            
        # Removed lines (-) vs added lines (+)
        if current_file == "_cleaned.txt":
            if line.startswith("-"):
                wrong_text = line[1:].strip()
                corrections.append(("removed", wrong_text))
            elif line.startswith("+"):
                correct_text = line[1:].strip()
                corrections.append(("added", correct_text))
    
    return corrections


def parse_corrections(diff_changes):
    """Pair removed/added lines to extract (wrong→correct) pairs."""
    pairs = []
    removals = [c[1] for c in diff_changes if c[0] == "removed" and c[1]]
    additions = [c[1] for c in diff_changes if c[0] == "added" and c[1]]
    
    # Simple heuristic: pair up closest removals/additions
    for rem in removals:
        best_match = None
        best_score = 0
        for add in additions:
            # Similar length strings = likely a correction
            if abs(len(rem) - len(add)) < 10 and rem != add:
                score = len(set(rem) & set(add))
                if score > best_score:
                    best_score = score
                    best_match = add
        if best_match and best_score > 5:
            pairs.append((rem, best_match))
    
    return pairs


def update_knowledge_base(correction_pairs, source_video):
    """Update knowledge_base.yaml with extracted corrections."""
    if not correction_pairs:
        print("📭 No new corrections extracted from this merge.")
        return
    
    with open(KB_PATH, "r", encoding="utf-8") as f:
        kb = yaml.safe_load(f)
    
    updated = False
    for wrong, correct in correction_pairs:
        # Skip if too long (likely sentences, not names)
        if len(wrong) > 50:
            continue
        
        # Check existing person names
        found = False
        for name, info in kb.get("person_names", {}).items():
            if name.lower() in correct.lower() or correct.lower() in name.lower():
                if wrong not in info["aliases"]:
                    info["aliases"].append(wrong)
                    updated = True
                    print(f"📚 Learned: {wrong} → {name} (from {source_video})")
                found = True
                break
        
        if not found:
            # Check if it looks like a name (short, not common words)
            if len(wrong) <= 10 and len(correct) <= 10 and wrong != correct:
                # Could be a name correction
                if "person_names" not in kb:
                    kb["person_names"] = {}
                kb["person_names"][correct] = {
                    "aliases": [wrong],
                    "description": f"(auto-learned from {source_video})",
                    "source": source_video,
                }
                updated = True
                print(f"📚 New person: {wrong} → {correct} (from {source_video})")
    
    if updated:
        kb["version"] = kb.get("version", 1) + 1
        kb["last_updated"] = __import__("datetime").datetime.now().isoformat()
        with open(KB_PATH, "w", encoding="utf-8") as f:
            yaml.dump(kb, f, allow_unicode=True, default_flow_style=False,
                     sort_keys=False)
        print(f"✅ Knowledge base updated to v{kb['version']}")
    else:
        print("📭 No new knowledge extracted.")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Learn from merged corrections")
    parser.add_argument("prefix", help="Video prefix (e.g. ep050)")
    args = parser.parse_args()

    print(f"🔍 Learning from merge: {args.prefix}", flush=True)

    diff = diff_with_git(args.prefix)
    if not diff:
        print("📭 No diff found — merge may not have transcript changes.")
        return

    changes = extract_changes_from_diff(diff, args.prefix)
    pairs = parse_corrections(changes)

    if pairs:
        print(f"📊 Found {len(pairs)} potential corrections:", flush=True)
        for wrong, correct in pairs[:10]:
            print(f"   {wrong[:50]} → {correct[:50]}", flush=True)
        
        update_knowledge_base(pairs, args.prefix)
    else:
        print("📭 No clear corrections found in this merge.", flush=True)

    # Show KB stats
    with open(KB_PATH, "r", encoding="utf-8") as f:
        kb = yaml.safe_load(f)
    print(f"\n📊 KB: {len(kb.get('person_names', {}))} people, "
          f"{len(kb.get('legal_terms', {}))} terms", flush=True)


if __name__ == "__main__":
    main()
