#!/usr/bin/env python3
"""Two-Tier Multi-AI Governance & Adversarial Peer-Review Gate.

Enforces strict separation of authority between autonomous AI operations and
human-in-the-loop capital/risk decisions:
  - Tier 1 (Core Production / Hard Risk Ceilings): ALWAYS requires explicit
    human approval (`ESCALATE_HUMAN`). Zero autonomous deploys permitted.
  - Tier 2 (Bounded Auxiliary Modules): Permits autonomous rollout ONLY when:
      1) No hard risk ceiling is breached;
      2) Automated unit tests & static analysis (clippy/linter) pass 100%;
      3) Out-of-sample / counterfactual validation passes robustness thresholds;
      4) BOTH independent AI reviewers (e.g., Gemini + Claude/Codex) sign off
         with `JOINT_AGREE`;
      5) Atomic backup + explicit rollback trigger are attached.

Pure governance framework: contains zero strategy, coin-selection, or order logic.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import List


class TargetTier(str, Enum):
    TIER1_CORE_PROD = "tier1_core_prod"
    TIER2_BOUNDED_AUX = "tier2_bounded_aux"


class GovernanceVerdict(str, Enum):
    AUTONOMOUS_DEPLOY_APPROVED = "AUTONOMOUS_DEPLOY_APPROVED"
    ESCALATE_HUMAN_MORNING_QUEUE = "ESCALATE_HUMAN_MORNING_QUEUE"
    REJECT_FAILED_EVIDENCE = "REJECT_FAILED_EVIDENCE"


@dataclass(frozen=True)
class ChangeProposal:
    proposal_id: str
    title: str
    target_tier: TargetTier
    touches_hard_risk_ceiling: bool
    tests_passed: bool
    linter_zero_warnings: bool
    oos_ci_lower_positive: bool
    leave_one_out_pass_ratio: float  # e.g., 1.0 means 100% of slices improved
    primary_ai_vote: str  # "AGREE" | "REJECT" | "UNCERTAIN"
    partner_ai_vote: str  # "AGREE" | "REJECT" | "UNCERTAIN"
    has_atomic_backup_and_rollback: bool


@dataclass(frozen=True)
class GovernanceDecision:
    proposal_id: str
    verdict: GovernanceVerdict
    reasons: List[str]


def evaluate_proposal(proposal: ChangeProposal, min_loo_ratio: float = 0.85) -> GovernanceDecision:
    """Evaluate a change proposal under Two-Tier Multi-AI Governance rules."""
    reasons: List[str] = []

    # Step 1: Hard evidence & engineering hygiene gates (cannot be bypassed)
    if not proposal.tests_passed:
        reasons.append("Unit/integration test suite did not pass 100%.")
    if not proposal.linter_zero_warnings:
        reasons.append("Static analysis / linter has unresolved warnings.")
    if not proposal.oos_ci_lower_positive:
        reasons.append("Out-of-sample 95% confidence interval lower bound is not positive (overfit risk).")
    if proposal.leave_one_out_pass_ratio < min_loo_ratio:
        reasons.append(
            f"Leave-one-out robustness {proposal.leave_one_out_pass_ratio:.1%} < required {min_loo_ratio:.0%}."
        )
    if proposal.primary_ai_vote == "REJECT" or proposal.partner_ai_vote == "REJECT":
        reasons.append(
            f"Adversarial peer-review vetoed proposal (primary={proposal.primary_ai_vote}, "
            f"partner={proposal.partner_ai_vote})."
        )

    if reasons:
        return GovernanceDecision(
            proposal_id=proposal.proposal_id,
            verdict=GovernanceVerdict.REJECT_FAILED_EVIDENCE,
            reasons=reasons,
        )

    # Step 2: Escalate anything touching Tier-1 core production or hard risk ceilings
    if proposal.target_tier == TargetTier.TIER1_CORE_PROD:
        reasons.append("Tier-1 Core Production changes strictly require Human-in-the-Loop approval.")
    if proposal.touches_hard_risk_ceiling:
        reasons.append("Hard risk-ceiling modifications strictly require explicit human sign-off.")
    if proposal.primary_ai_vote != "AGREE" or proposal.partner_ai_vote != "AGREE":
        reasons.append(
            f"Dual-AI consensus not reached (primary={proposal.primary_ai_vote}, "
            f"partner={proposal.partner_ai_vote}); escalating to human decision menu."
        )
    if not proposal.has_atomic_backup_and_rollback:
        reasons.append("Missing atomic pre-deploy backup or explicit rollback trigger.")

    if reasons:
        return GovernanceDecision(
            proposal_id=proposal.proposal_id,
            verdict=GovernanceVerdict.ESCALATE_HUMAN_MORNING_QUEUE,
            reasons=reasons,
        )

    return GovernanceDecision(
        proposal_id=proposal.proposal_id,
        verdict=GovernanceVerdict.AUTONOMOUS_DEPLOY_APPROVED,
        reasons=[
            "Tier-2 bounded scope verified within existing hard risk ceilings.",
            "100% tests + 0 linter warnings + positive OOS 95% CI + LOO robustness confirmed.",
            "Dual-AI JOINT AGREE recorded with atomic backup & rollback trigger.",
        ],
    )
