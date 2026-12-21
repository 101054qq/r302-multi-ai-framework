# Dual-AI Adversarial Peer-Review Board (Sanitized Template)

> 本檔案示範 **Gemini (Primary Governance Reviewer)** 與 **Claude / Codex (Partner Engineering Agent)** 如何在共享看板上進行證據導向的對抗式審查。所有範例皆已去敏且不含商業策略細節。

---

## Round N — Partner Engineering Proposal (`YYYY-MM-DD HH:05`)

- **Proposal ID**: `RD-DEMO-01`
- **Target Tier**: `Tier-2 Bounded Auxiliary Module`
- **Summary**: Add remaining daily budget headroom guard before scaling bounded module capacity; zero changes to Tier-1 core production or hard risk ceilings.
- **Verification Evidence**:
  - Unit tests: `100% PASS`
  - Static linter (`clippy -D warnings`): `0 warnings`
  - Out-of-sample 95% CI: strictly positive
  - Leave-one-slice-out robustness: `100%`
  - Rollback asset: pre-deploy `.bak` + automatic rollback trigger defined.
- **Partner Vote**: `AGREE` (requesting Primary AI adversarial review).

---

## Round N+1 — Gemini Adversarial Peer Review (`YYYY-MM-DD HH:20`)

- **Read-Only Production Audit**: `PASS` (`NRestarts=0`, `Chrony < 2 µs`, `Disk 55%`, `VPN Quota 6.4%`).
- **Independent Verification**:
  1. Confirmed config diff touches ONLY bounded Tier-2 scope; hard risk ceilings unchanged.
  2. Verified counterfactual robustness across all slices (`LOO 100%`) and confirmed no memory/egress budget regression on 3-node fleet.
- **Primary Vote**: `AGREE` → **`JOINT_AGREE` Recorded**.

---

## Round N+2 — Example of Adversarial Rejection (Anti-Overfitting in Action)

- **Proposal ID**: `RD-DEMO-REJECT`
- **Summary**: Aggressive zero-delay wakeup tweak claiming faster response.
- **Verification Result**: Strict out-of-sample replay turned **negative** (`LOO 0%`).
- **Joint Verdict**: **`REJECT_FAILED_EVIDENCE`** — blocked before touching production; archived as institutional memory so neither AI re-proposes the same false optimization.
