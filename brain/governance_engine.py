#!/usr/bin/env python3
"""Two-Tier Multi-AI Governance & Peer-Review Gate.

Enforces strict separation of authority between autonomous AI operations and
human-in-the-loop production decisions:
  - Tier 1 (Core Production / Hard Safety Ceilings): ALWAYS requires explicit
    human approval (`ESCALATE_HUMAN_MORNING_QUEUE`). Zero autonomous deploys.
  - Tier 2 (Bounded Auxiliary Services): Permits autonomous rollout ONLY when:
      1) No hard safety ceiling is modified;
      2) Automated unit/integration tests pass 100%;
      3) Static analysis / linter reports zero warnings;
      4) Offline sandbox smoke & resource-budget check passes;
      5) BOTH independent AI reviewers (e.g., Gemini + Claude/Codex) sign off
         with `AGREE`;
      6) Atomic backup + explicit rollback plan are attached.

Pure infrastructure governance framework: zero domain or strategy logic.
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
    touches_hard_safety_ceiling: bool
    tests_passed: bool
    linter_zero_warnings: bool
    sandbox_check_passed: bool
    primary_ai_vote: str  # "AGREE" | "REJECT" | "UNCERTAIN"
    partner_ai_vote: str  # "AGREE" | "REJECT" | "UNCERTAIN"
    has_atomic_backup_and_rollback: bool


@dataclass(frozen=True)
class GovernanceDecision:
    proposal_id: str
    verdict: GovernanceVerdict
    reasons: List[str]


def evaluate_proposal(proposal: ChangeProposal) -> GovernanceDecision:
    """Evaluate a change proposal under Two-Tier Multi-AI Governance rules."""
    reasons: List[str] = []

    # Step 1: Hard engineering hygiene gates (cannot be bypassed)
    if not proposal.tests_passed:
        reasons.append("Unit/integration test suite did not pass 100%.")
    if not proposal.linter_zero_warnings:
        reasons.append("Static analysis / linter has unresolved warnings.")
    if not proposal.sandbox_check_passed:
        reasons.append("Offline sandbox smoke / resource-budget check failed.")
    if proposal.primary_ai_vote == "REJECT" or proposal.partner_ai_vote == "REJECT":
        reasons.append(
            f"Dual-AI peer review vetoed proposal (primary={proposal.primary_ai_vote}, "
            f"partner={proposal.partner_ai_vote})."
        )

    if reasons:
        return GovernanceDecision(
            proposal_id=proposal.proposal_id,
            verdict=GovernanceVerdict.REJECT_FAILED_EVIDENCE,
            reasons=reasons,
        )

    # Step 2: Escalate anything touching Tier-1 core production or hard safety ceilings
    if proposal.target_tier == TargetTier.TIER1_CORE_PROD:
        reasons.append("Tier-1 Core Production changes strictly require Human-in-the-Loop approval.")
    if proposal.touches_hard_safety_ceiling:
        reasons.append("Hard safety-ceiling modifications strictly require explicit human sign-off.")
    if proposal.primary_ai_vote != "AGREE" or proposal.partner_ai_vote != "AGREE":
        reasons.append(
            f"Dual-AI consensus not reached (primary={proposal.primary_ai_vote}, "
            f"partner={proposal.partner_ai_vote}); escalating to human decision menu."
        )
    if not proposal.has_atomic_backup_and_rollback:
        reasons.append("Missing atomic pre-deploy backup or explicit rollback plan.")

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
            "Tier-2 bounded scope verified within existing hard safety ceilings.",
            "100% tests + 0 linter warnings + sandbox smoke check confirmed.",
            "Dual-AI JOINT AGREE recorded with atomic backup & rollback plan.",
        ],
    )
