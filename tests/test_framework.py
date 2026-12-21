"""Unit & integration test suite for the R302 Multi-AI Governance & FinOps Framework."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "brain"))

import adaptive_budget as ab
import governance_engine as ge
import partner_provider as pp
import vps_finops_auditor as finops


def test_partner_provider_normalization_and_rate_limit_detection(tmp_path: Path) -> None:
    assert pp.normalize_provider("gpt") == "codex"
    assert pp.normalize_provider("OpenAI") == "codex"
    assert pp.normalize_provider("claude") == "claude"
    assert pp.normalize_provider(None) == "claude"

    assert pp.is_rate_limited("HTTP 429 Too Many Requests: try again in 5m")
    assert pp.is_rate_limited("You hit your usage limit. Try again later.")
    assert not pp.is_rate_limited("PASS: integrity audit clean")

    pol = tmp_path / "policy.json"
    pol.write_text(json.dumps({"partner_provider": "gpt", "codex_reasoning_effort": "high"}), encoding="utf-8")
    cfg = pp.get_provider_config(pol)
    assert cfg["provider"] == "codex"
    cmd = pp.build_codex_exec_cmd(cfg, cwd=tmp_path)
    assert "exec" in cmd and 'model_reasoning_effort="high"' in cmd and cmd[-1] == "-"


def test_adaptive_budget_bidirectional_cadence() -> None:
    pol = ab.BudgetPolicy(current_interval_hours=2, cadence_ladder_hours=[2, 4, 6, 8, 12], recover_after_clean_ticks=3)

    # Rate limit steps 2h -> 4h -> 6h and enters CONSERVE
    ab.step_budget_policy(pol, rate_limited=True, exit_code=1)
    assert pol.current_interval_hours == 4
    assert pol.budget_state == "CONSERVE"
    assert pol.allow_proactive_work is False

    ab.step_budget_policy(pol, rate_limited=True, exit_code=1)
    assert pol.current_interval_hours == 6
    assert pol.budget_state == "CONSERVE"

    # 3 consecutive clean ticks recover 6h -> 4h
    for _ in range(3):
        ab.step_budget_policy(pol, rate_limited=False, exit_code=0)
    assert pol.current_interval_hours == 4
    assert pol.budget_state == "BALANCED"

    # 3 more clean ticks recover 4h -> 2h and restore AMPLE
    for _ in range(3):
        ab.step_budget_policy(pol, rate_limited=False, exit_code=0)
    assert pol.current_interval_hours == 2
    assert pol.budget_state == "AMPLE"
    assert pol.allow_proactive_work is True


def test_two_tier_governance_enforcement() -> None:
    # 1) Tier-1 Core Production ALWAYS escalates to Human-in-the-Loop even with dual-AI agreement
    tier1 = ge.ChangeProposal(
        proposal_id="P-001",
        title="Core runtime telemetry hygiene patch",
        target_tier=ge.TargetTier.TIER1_CORE_PROD,
        touches_hard_risk_ceiling=False,
        tests_passed=True,
        linter_zero_warnings=True,
        oos_ci_lower_positive=True,
        leave_one_out_pass_ratio=1.0,
        primary_ai_vote="AGREE",
        partner_ai_vote="AGREE",
        has_atomic_backup_and_rollback=True,
    )
    assert ge.evaluate_proposal(tier1).verdict == ge.GovernanceVerdict.ESCALATE_HUMAN_MORNING_QUEUE

    # 2) Tier-2 bounded module with full evidence + dual-AI JOINT AGREE is approved
    tier2_ok = ge.ChangeProposal(
        proposal_id="P-002",
        title="Bounded headroom safety guard refinement",
        target_tier=ge.TargetTier.TIER2_BOUNDED_AUX,
        touches_hard_risk_ceiling=False,
        tests_passed=True,
        linter_zero_warnings=True,
        oos_ci_lower_positive=True,
        leave_one_out_pass_ratio=1.0,
        primary_ai_vote="AGREE",
        partner_ai_vote="AGREE",
        has_atomic_backup_and_rollback=True,
    )
    assert ge.evaluate_proposal(tier2_ok).verdict == ge.GovernanceVerdict.AUTONOMOUS_DEPLOY_APPROVED

    # 3) Overfit candidate (negative OOS CI / LOO=0%) is strictly rejected
    overfit = ge.ChangeProposal(
        proposal_id="P-003",
        title="Zero-latency wakeup tweak (negative OOS)",
        target_tier=ge.TargetTier.TIER2_BOUNDED_AUX,
        touches_hard_risk_ceiling=False,
        tests_passed=True,
        linter_zero_warnings=True,
        oos_ci_lower_positive=False,
        leave_one_out_pass_ratio=0.0,
        primary_ai_vote="REJECT",
        partner_ai_vote="REJECT",
        has_atomic_backup_and_rollback=True,
    )
    assert ge.evaluate_proposal(overfit).verdict == ge.GovernanceVerdict.REJECT_FAILED_EVIDENCE

    # 4) Hard risk-ceiling change ALWAYS escalates to human
    ceiling_bump = ge.ChangeProposal(
        proposal_id="P-004",
        title="Raise daily hard risk ceiling",
        target_tier=ge.TargetTier.TIER2_BOUNDED_AUX,
        touches_hard_risk_ceiling=True,
        tests_passed=True,
        linter_zero_warnings=True,
        oos_ci_lower_positive=True,
        leave_one_out_pass_ratio=1.0,
        primary_ai_vote="AGREE",
        partner_ai_vote="AGREE",
        has_atomic_backup_and_rollback=True,
    )
    assert ge.evaluate_proposal(ceiling_bump).verdict == ge.GovernanceVerdict.ESCALATE_HUMAN_MORNING_QUEUE


def test_vps_finops_metered_rejection_and_cost_savings() -> None:
    # High-egress workload (>1.8 TB/mo) rejected on 1.5 TB Lightsail node
    heavy_egress = finops.WorkloadRequest(
        workload_id="W-EGRESS",
        description="High-frequency tick stream daemon",
        target_node="lightsail_edge",
        estimated_peak_rss_mib=180.0,
        estimated_egress_gb_mo=1850.0,
        estimated_disk_gb=5.0,
    )
    v1 = finops.audit_workload_placement(heavy_egress)
    assert v1.allowed is False
    assert any("egress" in r.lower() for r in v1.reasons)

    # 422.8 MiB replay workload rejected on 909 MiB 0-Swap Lightsail node
    heavy_ram = finops.WorkloadRequest(
        workload_id="W-REPLAY",
        description="Full-directory offline replay",
        target_node="lightsail_edge",
        estimated_peak_rss_mib=422.8,
        estimated_egress_gb_mo=10.0,
        estimated_disk_gb=2.0,
        is_offline_rd=True,
    )
    v2 = finops.audit_workload_placement(heavy_ram)
    assert v2.allowed is False
    assert v2.recommended_node == "contabo_rd"

    # Lean telemetry radar passes cleanly on Lightsail
    radar = finops.WorkloadRequest(
        workload_id="W-RADAR",
        description="5-venue public telemetry radar",
        target_node="lightsail_edge",
        estimated_peak_rss_mib=120.0,
        estimated_egress_gb_mo=96.0,
        estimated_disk_gb=2.4,
    )
    assert finops.audit_workload_placement(radar).allowed is True

    # Cost savings check ($3.00/day -> $0.27/day = 91.0% savings)
    cost = finops.compare_monthly_cloud_cost()
    assert cost["baseline_daily_usd"] == 3.00
    assert cost["optimized_daily_usd"] == 0.27
    assert cost["savings_pct"] == 91.0
    assert finops.evaluate_quota_guard(96.25, 1500.0)[0] == "NORMAL"
    assert finops.evaluate_quota_guard(1450.0, 1500.0)[0] == "HARD_CUTOFF"
