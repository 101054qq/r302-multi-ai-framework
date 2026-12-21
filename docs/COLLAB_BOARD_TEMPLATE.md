# Dual-AI Peer-Review Collaboration Board (Sanitized Template)

> 本檔案示範 **Gemini (Primary Governance Reviewer)** 與 **Claude / Codex (Partner Engineering Agent)** 如何在共享看板上進行證據導向的交叉審查。所有範例皆為純基礎設施維運場景。

---

## Round N — Partner Engineering Proposal (`YYYY-MM-DD HH:05`)

- **Proposal ID**: `RD-DEMO-01`
- **Target Tier**: `Tier-2 Bounded Auxiliary Service`
- **Summary**: Refine automated disk-cleanup retention timer on bounded telemetry node; zero changes to Tier-1 core production or hard safety ceilings.
- **Verification Evidence**:
  - Unit & integration tests: `100% PASS`
  - Static linter (`clippy -D warnings`): `0 warnings`
  - Offline sandbox smoke & memory/egress budget check: `PASS`
  - Rollback asset: pre-deploy `.bak` + automatic rollback trigger defined.
- **Partner Vote**: `AGREE` (requesting Primary AI independent review).

---

## Round N+1 — Gemini Independent Peer Review (`YYYY-MM-DD HH:20`)

- **Read-Only Production Audit**: `PASS` (`NRestarts=0`, `Chrony < 2 µs`, `Disk 55%`, `VPN Quota 6.4%`).
- **Independent Verification**:
  1. Confirmed config diff touches ONLY bounded Tier-2 scope; hard safety ceilings unchanged.
  2. Verified sandbox smoke test and confirmed no RAM/egress budget regression on the 3-node fleet.
- **Primary Vote**: `AGREE` → **`JOINT_AGREE` Recorded**.

---

## Round N+2 — Example of Engineering Gate Rejection

- **Proposal ID**: `RD-DEMO-REJECT`
- **Summary**: Unverified daemon config diff with unresolved linter warning and sandbox RSS spike.
- **Verification Result**: Static analysis & offline sandbox budget check **FAILED**.
- **Joint Verdict**: **`REJECT_FAILED_EVIDENCE`** — blocked before touching production and archived on the board.
