#!/usr/bin/env bash
# Example: Daily 08:00 Answer-First Morning Decision Menu Generator
# Cron: 0 8 * * * /path/to/brain/morning_briefing.example.sh
set -euo pipefail

STATE_DIR="${R302_STATE_DIR:-./state}"
OUT_DIR="${STATE_DIR}/briefings"
mkdir -p "$OUT_DIR"
OUT="${OUT_DIR}/$(date '+%Y-%m-%d')_0800.md"

PROMPT='Daily 08:00 Answer-First Operations Briefing & Major Decision Menu:
Summarize ONLY high-impact decisions requiring human sign-off at the top (with explicit options 1A/1B), followed by:
  0. Decisions Pending Human Approval (Tier-1 changes, hard risk-ceiling changes, or dual-AI disagreements)
  1. Overnight Autonomous Hygiene & 3-Node Cloud Health (CPU, RAM, Disk, Egress Quota Guard, Chrony clock)
  2. Production Read-Only Integrity Audit Summary (PASS/FAIL, zero unauthorized changes)
  3. Overnight Dual-AI Maintenance & Verification Summary (including rejected unverified proposals for transparency)'

# agy -p "$PROMPT" --print-timeout 20m > "$OUT"
echo "# Morning Briefing Template ($(date '+%Y-%m-%d'))" > "$OUT"
ln -sfn "$OUT" "${OUT_DIR}/latest.md"
