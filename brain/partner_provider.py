#!/usr/bin/env python3
"""Dual-provider CLI abstraction (Claude Code CLI / OpenAI Codex CLI).

Enables zero-downtime hot-swapping between partner LLM CLIs via a single
policy JSON file without modifying systemd units, cron jobs, or monitoring.
Strategy-agnostic: contains zero trading, coin-selection, or order logic.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_CLAUDE_BIN = os.environ.get("CLAUDE_BIN", "claude")
DEFAULT_CODEX_BIN = os.environ.get("CODEX_BIN", "codex")
VALID_REASONING_EFFORTS = frozenset({"low", "medium", "high", "xhigh"})

# Unified rate-limit / quota / capacity detector spanning Anthropic & OpenAI CLIs
RATE_LIMIT_RE = re.compile(
    r"rate.?limit|usage.?limit|quota|insufficient_quota|too many requests|"
    r"\b429\b|overloaded|hit your (?:\S+\s+){0,3}limit|credit balance|try again in",
    re.I,
)


def normalize_provider(raw: Any) -> str:
    """Normalize provider alias ('gpt', 'openai', 'codex' -> 'codex'; default 'claude')."""
    val = str(raw or "claude").strip().lower()
    if val in ("codex", "gpt", "openai"):
        return "codex"
    return "claude"


def get_provider_config(policy_file: Path) -> Dict[str, Any]:
    """Read provider configuration safely with fallback defaults."""
    data: Dict[str, Any] = {}
    if policy_file.exists():
        try:
            loaded = json.loads(policy_file.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except Exception:
            data = {}

    provider = normalize_provider(data.get("partner_provider", "claude"))
    claude_bin = str(data.get("claude_bin") or DEFAULT_CLAUDE_BIN).strip() or DEFAULT_CLAUDE_BIN
    codex_bin = str(data.get("codex_bin") or DEFAULT_CODEX_BIN).strip() or DEFAULT_CODEX_BIN
    codex_model = str(data.get("codex_model") or "").strip()
    effort = str(data.get("codex_reasoning_effort") or "").strip().lower()
    if effort and effort not in VALID_REASONING_EFFORTS:
        effort = ""

    return {
        "provider": provider,
        "claude_bin": claude_bin,
        "codex_bin": codex_bin,
        "codex_model": codex_model,
        "codex_reasoning_effort": effort,
    }


def is_rate_limited(text: str) -> bool:
    """Return True if CLI stdout/stderr matches any known quota or rate-limit signature."""
    return bool(text and RATE_LIMIT_RE.search(text))


def build_codex_exec_cmd(
    cfg: Dict[str, Any],
    cwd: Optional[Path] = None,
    ephemeral: bool = True,
) -> List[str]:
    """Construct headless OpenAI Codex CLI argv (reads prompt via stdin)."""
    cmd = [
        cfg.get("codex_bin") or DEFAULT_CODEX_BIN,
        "exec",
        "--skip-git-repo-check",
        "--color",
        "never",
    ]
    if ephemeral:
        cmd.append("--ephemeral")
    if cwd is not None:
        cmd.extend(["-C", str(cwd)])
    model = str(cfg.get("codex_model") or "").strip()
    if model:
        cmd.extend(["-m", model])
    effort = str(cfg.get("codex_reasoning_effort") or "").strip().lower()
    if effort and effort in VALID_REASONING_EFFORTS:
        cmd.extend(["-c", f'model_reasoning_effort="{effort}"'])
    cmd.append("-")
    return cmd


def build_claude_exec_cmd(
    cfg: Dict[str, Any],
    session_id: Optional[str] = None,
    resume: bool = False,
    session_name: str = "r302-supervisor",
) -> List[str]:
    """Construct headless Anthropic Claude Code CLI argv (reads prompt via stdin)."""
    cmd = [cfg.get("claude_bin") or DEFAULT_CLAUDE_BIN, "-p"]
    if session_id:
        if resume:
            cmd.extend(["--resume", session_id])
        else:
            cmd.extend(["--session-id", session_id, "--name", session_name])
    return cmd
