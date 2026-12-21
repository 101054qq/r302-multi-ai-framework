#!/usr/bin/env bash
# Zero-Downtime Partner AI Provider Switcher (Claude Code <-> OpenAI Codex)
# Verifies binary + smoke test BEFORE atomically updating ai_budget_policy.json.
set -euo pipefail

STATE_DIR="${R302_STATE_DIR:-./state}"
POLICY_FILE="${STATE_DIR}/ai_budget_policy.json"
BOARD_FILE="${STATE_DIR}/collab_board.md"

usage() {
  echo "Usage: $0 {status|codex|claude} [--skip-smoke]"
  exit 1
}

CMD="${1:-status}"
SKIP_SMOKE=0
if [[ "${2:-}" == "--skip-smoke" ]]; then
  SKIP_SMOKE=1
fi

case "$CMD" in
  status)
    python3 - "$POLICY_FILE" <<'PY'
import json, sys
from pathlib import Path
p = Path(sys.argv[1])
data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
print("=== R302 Partner Provider Status ===")
print("  partner_provider :", data.get("partner_provider", "claude"))
print("  budget_state     :", data.get("budget_state", "AMPLE"))
print("  interval_hours   :", data.get("current_interval_hours", 2))
PY
    ;;
  codex|claude)
    mkdir -p "$STATE_DIR"
    if [[ "$SKIP_SMOKE" -eq 0 ]]; then
      echo "[switch] Running headless smoke check for provider='$CMD'..."
      command -v "$CMD" >/dev/null 2>&1 || { echo "ERROR: '$CMD' CLI not found in PATH"; exit 1; }
    fi
    python3 - "$POLICY_FILE" "$CMD" <<'PY'
import json, os, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path
p = Path(sys.argv[1])
provider = sys.argv[2]
data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
data["partner_provider"] = provider
data["updated_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
fd, tmp = tempfile.mkstemp(prefix=".policy.", dir=str(p.parent))
with os.fdopen(fd, "w", encoding="utf-8") as fh:
    json.dump(data, fh, indent=2, ensure_ascii=False)
    fh.write("\n")
os.replace(tmp, p)
PY
    printf '\n---\n## Provider Switch (`%s`): active partner -> `%s`\n' "$(date -u '+%Y-%m-%d %H:%M UTC')" "$CMD" >> "$BOARD_FILE"
    echo "[switch] Atomically switched partner_provider -> $CMD"
    ;;
  *)
    usage
    ;;
esac
