#!/usr/bin/env bash
# Continuous transcription queue for hong-loke-analysis
# Processes audio files one at a time, never stops.
# Usage: ./scripts/transcribe_queue.sh [--once]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
VENV_PYTHON="/home/zach/.hermes/hermes-agent/venv/bin/python3"
TRANSCRIBE="$SCRIPT_DIR/transcribe_audio.py"
LOG_DIR="$PROJECT_DIR/logs"
mkdir -p "$LOG_DIR"

echo "[$(date '+%H:%M:%S')] 🎬 Transcription queue started"
echo "[$(date '+%H:%M:%S')] 📁 Project: $PROJECT_DIR"
echo ""

# Queue: input_file|output_prefix|subdir
# Already done: ep01_keyludian, ep02_keyludian, ep021, ep027_aoxiang
# Running: ep028
process_file() {
    local infile="$1"
    local prefix="$2"
    local subdir="$3"
    local audio_path="$PROJECT_DIR/videos/$subdir/$infile"

    # Try .mp3 first, then .webm
    if [ ! -f "$audio_path" ]; then
        local alt_path="${audio_path%.mp3}.webm"
        if [ -f "$alt_path" ]; then
            audio_path="$alt_path"
        else
            echo "[$(date '+%H:%M:%S')] ⚠️  Skipping $infile — not found in videos/$subdir/"
            return
        fi
    fi

    echo "[$(date '+%H:%M:%S')] ▶️  Queue: $prefix ← $subdir/$infile"
    echo "[$(date '+%H:%M:%S')]    File: $(ls -lh "$audio_path" | awk '{print $5}')"
    echo "[$(date '+%H:%M:%S')]    Log:  $LOG_DIR/${prefix}.log"
    echo ""

    $VENV_PYTHON "$TRANSCRIBE" "$audio_path" "$prefix" 2>&1 | tee -a "$LOG_DIR/${prefix}.log"
    EXIT_CODE=$?

    echo ""
    echo "[$(date '+%H:%M:%S')] $([ $EXIT_CODE -eq 0 ] && echo '✅' || echo '❌') Done: $prefix (exit: $EXIT_CODE)"
    echo ""
}

# === SELF-PRODUCED (翱翔直播) ===
# ep028 was interrupted last time — restart it first
process_file "ep028.mp3" "ep028_aoxiang" "self-produced"
process_file "3b74njrl61c.mp3" "ep003_2026" "self-produced"
process_file "ESMUTX0DbLE.webm" "ep030" "self-produced"
process_file "fJ_Vn5vMgEY.webm" "ep031" "self-produced"
process_file "l8i-9AKfoWM.webm" "ep032" "self-produced"
process_file "9wy7izc12x4.webm" "ep044_2025" "self-produced"
process_file "YNJLFRYkjdY.webm" "ep056" "self-produced"
process_file "8KpN3rFOsDY.webm" "ep087" "self-produced"
process_file "1DhUC62xSC0.webm" "ep099" "self-produced"
process_file "UcRg6bMVdRs.webm" "ep100" "self-produced"
process_file "E3Ci7dhk5Ns.webm" "ep005_2026" "self-produced"
process_file "eN9geOsmBlM.webm" "ep008_2026" "self-produced"
process_file "T6fNL5C8PVk.webm" "ep025_2026" "self-produced"
process_file "Vkcz-7FYyB0.webm" "ep026_2026" "self-produced"
process_file "c4LFr9q-tNw.webm" "ep042_2026" "self-produced"
process_file "5rSWxuayy_Q.webm" "ep044_2026" "self-produced"
process_file "T-mA6tHJbtI.webm" "ep045_2026" "self-produced"
process_file "AfRVuQqOJ3U.webm" "afrvuq_news" "self-produced"

echo "[$(date '+%H:%M:%S')] 🏁 Queue complete — all files processed!"
