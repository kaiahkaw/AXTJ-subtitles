#!/bin/bash
# Watcher for transcript JSON completion
# Logs to /tmp/transcript_watch.log
while true; do
  EP021_DONE=0
  EP027_DONE=0
  EP021_GONE=0
  EP027_GONE=0
  
  [ -f /tmp/ep021_transcript.json ] && [ -s /tmp/ep021_transcript.json ] && EP021_DONE=1
  [ -f /tmp/ep027_transcript.json ] && [ -s /tmp/ep027_transcript.json ] && EP027_DONE=1
  kill -0 3970243 2>/dev/null || EP021_GONE=1
  kill -0 3968327 2>/dev/null || EP027_GONE=1
  
  TS=$(date '+%H:%M:%S')
  
  if [ $EP021_DONE -eq 1 ] && [ $EP027_DONE -eq 1 ]; then
    echo "[$TS] ✅ BOTH DONE! Ep021=$(du -h /tmp/ep021_transcript.json | cut -f1) Ep027=$(du -h /tmp/ep027_transcript.json | cut -f1)"
    exit 0
  fi
  
  # Report any completions
  [ $EP021_DONE -eq 1 ] && echo "[$TS] ✅ Ep021 JSON ready ($(du -h /tmp/ep021_transcript.json | cut -f1))"
  [ $EP027_DONE -eq 1 ] && echo "[$TS] ✅ Ep027 JSON ready ($(du -h /tmp/ep027_transcript.json | cut -f1))"
  
  # Report process exits without output (error)
  [ $EP021_GONE -eq 1 ] && [ $EP021_DONE -eq 0 ] && echo "[$TS] ❌ Ep021 process died but no output!" && exit 1
  [ $EP027_GONE -eq 1 ] && [ $EP027_DONE -eq 0 ] && echo "[$TS] ❌ Ep027 process died but no output!" && exit 1
  
  sleep 120
done