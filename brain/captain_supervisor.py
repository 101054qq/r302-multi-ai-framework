#!/usr/bin/env python3
"""24/7 Provider-Agnostic Supervisor Daemon (Sanitized Framework Edition).

Periodically invokes the configured partner AI CLI (Claude Code or OpenAI Codex)
on an adaptive cadence ladder, detects rate limits automatically, backs off into
CONSERVE mode on quota pressure, and writes crash-safe atomic JSON state.

Zero exchange API calls, zero coin selection, zero order execution logic.
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adaptive_budget as ab
import partner_provider as pp

TZ_LOCAL = ZoneInfo(os.environ.get("R302_TZ", "Asia/Taipei"))
WORK_DIR = Path(os.environ.get("R302_WORK_DIR", ".")).resolve()
STATE_DIR = Path(os.environ.get("R302_STATE_DIR", "./state")).resolve()
POLICY_FILE = STATE_DIR / "ai_budget_policy.json"
STATE_FILE = STATE_DIR / "captain_supervisor_state.json"
MISSION_FILE = STATE_DIR / "captain_mission.md"
RUNS_DIR = STATE_DIR / "captain_runs"

RUNNING = True


def _handle_sig(_signum, _frame) -> None:
    global RUNNING
    RUNNING = False


signal.signal(signal.SIGTERM, _handle_sig)
signal.signal(signal.SIGINT, _handle_sig)


def load_policy() -> ab.BudgetPolicy:
    if POLICY_FILE.exists():
        try:
            return ab.BudgetPolicy.from_dict(json.loads(POLICY_FILE.read_text(encoding="utf-8")))
        except Exception:
            pass
    return ab.BudgetPolicy()


def next_scheduled_tick(interval_hours: int, anchor_hour: int = 8, minute: int = 5) -> datetime:
    interval_hours = max(1, interval_hours)
    now = datetime.now(TZ_LOCAL)
    cand = now.replace(minute=minute, second=0, microsecond=0)
    if cand <= now + timedelta(seconds=60):
        cand += timedelta(hours=1)
    while ((cand.hour - anchor_hour) % interval_hours) != 0:
        cand += timedelta(hours=1)
    return cand


def invoke_partner_once(prompt: str, log_path: Path, provider_cfg: dict, dry_run: bool = False) -> tuple[int, str]:
    provider = provider_cfg["provider"]
    if dry_run:
        msg = f"[DRY-RUN] provider={provider} prompt_len={len(prompt)} -> OK\n"
        log_path.write_text(msg, encoding="utf-8")
        return 0, msg

    mission = MISSION_FILE.read_text(encoding="utf-8") if MISSION_FILE.exists() else ""
    full_prompt = f"{mission}\n\n---\n{prompt}" if mission else prompt

    if provider == "codex":
        cmd = pp.build_codex_exec_cmd(provider_cfg, cwd=WORK_DIR, ephemeral=True)
    else:
        sid = str(uuid.uuid4())
        cmd = pp.build_claude_exec_cmd(provider_cfg, session_id=sid, resume=False)

    res = subprocess.run(
        cmd,
        input=full_prompt,
        text=True,
        cwd=str(WORK_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=900,
    )
    out = res.stdout or ""
    log_path.write_text(out, encoding="utf-8")
    return res.returncode, out


def run_once(dry_run: bool = False) -> int:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    RUNS_DIR.mkdir(parents=True, exist_ok=True)

    policy = load_policy()
    provider_cfg = pp.get_provider_config(POLICY_FILE)
    start_utc = datetime.now(timezone.utc)
    log_path = RUNS_DIR / f"tick_{start_utc.strftime('%Y%m%d_%H%M%SZ')}.log"

    prompt = (
        "Scheduled read-only system audit & dual-AI collaboration board sync. "
        "Verify fleet health, review open peer-review threads, and enforce Two-Tier Governance: "
        "NEVER deploy Tier-1 production changes without explicit human sign-off."
    )
    rc, output = invoke_partner_once(prompt, log_path, provider_cfg, dry_run=dry_run)
    rate_limited = pp.is_rate_limited(output)

    updated = ab.step_budget_policy(policy, rate_limited=rate_limited, exit_code=rc)
    ab.atomic_write_json(POLICY_FILE, updated.to_dict())
    ab.atomic_write_json(
        STATE_FILE,
        {
            "provider": provider_cfg["provider"],
            "supervisor_pid": os.getpid(),
            "phase": "idle",
            "budget_state": updated.budget_state,
            "interval_hours": updated.current_interval_hours,
            "last_exit_code": rc,
            "rate_limited": rate_limited,
            "next_run_local": next_scheduled_tick(updated.current_interval_hours).isoformat(timespec="seconds"),
            "last_log_file": str(log_path),
            "updated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
    )
    return rc


def main() -> int:
    parser = argparse.ArgumentParser(description="R302 Provider-Agnostic AI Supervisor Daemon")
    parser.add_argument("--once", action="store_true", help="Run a single tick and exit")
    parser.add_argument("--dry-run", action="store_true", help="Simulate invocation without calling external LLM CLI")
    args = parser.parse_args()

    if args.once:
        return run_once(dry_run=args.dry_run)

    while RUNNING:
        run_once(dry_run=args.dry_run)
        policy = load_policy()
        nxt = next_scheduled_tick(policy.current_interval_hours)
        while RUNNING and datetime.now(TZ_LOCAL) < nxt:
            time.sleep(10)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
