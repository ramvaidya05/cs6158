#!/bin/zsh
# Free-tier RQ1 driver: try each model in turn; each stops on its daily quota or persistent overload.
cd "$(dirname "$0")/.."
for m in gemini-3-flash-preview gemini-4-hydrogen gemini-3.5-flash-lite gemini-3.1-flash-lite; do
  echo "=== model $m $(date -u +%FT%TZ)"
  STATE_STUDY_MODEL=$m /opt/homebrew/bin/python3.12 -m state_study.rq1_repair --subjects validator codec cli --limit 30 | grep -v "prompts=" | grep -v "skipped (bug started"
done
