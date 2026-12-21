#!/usr/bin/env python3
"""Bidirectional Adaptive AI Quota & Cadence State Machine.

Automatically steps execution intervals up along a configurable cadence ladder
(e.g., 2h -> 4h -> 6h -> 8h -> 12h) when any LLM provider reports rate/quota
pressure, switching the fleet to lean read-only CONSERVE mode. After N
consecutive clean runs, automatically recovers cadence back toward AMPLE.
"""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


@dataclass
class BudgetPolicy:
    partner_provider: str = "claude"
    budget_state: str = "AMPLE"  # AMPLE | BALANCED | CONSERVE
    allow_proactive_work: bool = True
    auto_adjust_enabled: bool = True
    cadence_ladder_hours: List[int] = field(default_factory=lambda: [2, 4, 6, 8, 12])
    min_ample_interval_hours: int = 2
    baseline_interval_hours: int = 4
    current_interval_hours: int = 2
    consecutive_clean_ticks: int = 0
    recover_after_clean_ticks: int = 3
    last_rate_limit_utc: str = ""
    updated_at_utc: str = ""

    def schedule_slots_str(self, anchor_hour: int = 8, minute: int = 5) -> str:
        hours = [h for h in range(24) if ((h - anchor_hour) % self.current_interval_hours) == 0]
        return ", ".join(f"{h:02d}:{minute:02d}" for h in hours)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "partner_provider": self.partner_provider,
            "budget_state": self.budget_state,
            "allow_proactive_work": self.allow_proactive_work,
            "auto_adjust_enabled": self.auto_adjust_enabled,
            "cadence_ladder_hours": self.cadence_ladder_hours,
            "min_ample_interval_hours": self.min_ample_interval_hours,
            "baseline_interval_hours": self.baseline_interval_hours,
            "current_interval_hours": self.current_interval_hours,
            "schedule_slots": self.schedule_slots_str(),
            "consecutive_clean_ticks": self.consecutive_clean_ticks,
            "recover_after_clean_ticks": self.recover_after_clean_ticks,
            "last_rate_limit_utc": self.last_rate_limit_utc,
            "updated_at_utc": self.updated_at_utc,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BudgetPolicy":
        return cls(
            partner_provider=str(data.get("partner_provider", "claude")),
            budget_state=str(data.get("budget_state", "AMPLE")),
            allow_proactive_work=bool(data.get("allow_proactive_work", True)),
            auto_adjust_enabled=bool(data.get("auto_adjust_enabled", True)),
            cadence_ladder_hours=sorted({int(x) for x in data.get("cadence_ladder_hours", [2, 4, 6, 8, 12])})
            or [2, 4, 6, 8, 12],
            min_ample_interval_hours=int(data.get("min_ample_interval_hours", 2)),
            baseline_interval_hours=int(data.get("baseline_interval_hours", 4)),
            current_interval_hours=int(data.get("current_interval_hours", 2)),
            consecutive_clean_ticks=int(data.get("consecutive_clean_ticks", 0)),
            recover_after_clean_ticks=int(data.get("recover_after_clean_ticks", 3)),
            last_rate_limit_utc=str(data.get("last_rate_limit_utc", "")),
            updated_at_utc=str(data.get("updated_at_utc", "")),
        )


def step_budget_policy(
    policy: BudgetPolicy,
    *,
    rate_limited: bool,
    exit_code: int,
    now_utc: datetime | None = None,
) -> BudgetPolicy:
    """Apply one tick outcome to the adaptive budget state machine."""
    if not policy.auto_adjust_enabled:
        return policy

    now = now_utc or datetime.now(timezone.utc)
    ladder = sorted(set(policy.cadence_ladder_hours)) or [2, 4, 6, 8, 12]
    cur = policy.current_interval_hours
    clean = policy.consecutive_clean_ticks
    changed = False

    if rate_limited:
        higher = [x for x in ladder if x > cur]
        if higher:
            cur = higher[0]
        clean = 0
        policy.last_rate_limit_utc = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        changed = True
    elif exit_code == 0:
        clean += 1
        changed = True
        if cur > policy.min_ample_interval_hours and clean >= policy.recover_after_clean_ticks:
            lower = sorted(
                [x for x in ladder if policy.min_ample_interval_hours <= x < cur],
                reverse=True,
            )
            cur = lower[0] if lower else policy.min_ample_interval_hours
            clean = 0

    if changed:
        if rate_limited:
            bstate = "CONSERVE"
        elif cur <= policy.min_ample_interval_hours or (
            cur <= policy.baseline_interval_hours and clean >= 2
        ):
            bstate = "AMPLE"
        elif cur <= policy.baseline_interval_hours:
            bstate = "BALANCED"
        else:
            bstate = "CONSERVE"

        policy.current_interval_hours = cur
        policy.consecutive_clean_ticks = clean
        policy.budget_state = bstate
        policy.allow_proactive_work = bstate == "AMPLE"
        policy.updated_at_utc = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    return policy


def atomic_write_json(path: Path, data: Any) -> None:
    """Crash-safe atomic JSON write (temp file + os.replace) preventing partial reads."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    tmp_path = Path(tmp)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise
