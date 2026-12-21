#!/usr/bin/env python3
"""AI-Driven 3-Node VPS FinOps & Quota-Guard Auditor.

Models and enforces cloud cost optimization across a 3-node heterogeneous topology:
  - Node A (Budget High-RAM VPS, e.g., Contabo 6 vCPU / 12 GiB): Heavy builds,
    backtests, and 24/7 Multi-AI daemons.
  - Node B (Low-Cost ARM64 Prod Node, e.g., AWS t4g.medium 2 vCPU / 3.8 GiB):
    Strictly isolated lightweight Rust runtime (zero offline workloads).
  - Node C (Low-Cost Edge Radar Node, e.g., AWS Lightsail 909 MiB / 0 Swap,
    1.5 TB transfer bundle): Public telemetry radar + WireGuard VPN + Quota Guard.

Demonstrates AI-assisted 'Metered Rejection' (blocking workloads that would blow
RAM/egress budgets before deployment) and monthly cost savings vs a monolithic
cloud instance.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class NodeSpec:
    name: str
    role: str
    vcpu: int
    ram_mib: int
    disk_gb: int
    egress_cap_gb_mo: float
    monthly_cost_usd: float
    allow_offline_workloads: bool = False


@dataclass(frozen=True)
class WorkloadRequest:
    workload_id: str
    description: str
    target_node: str
    estimated_peak_rss_mib: float
    estimated_egress_gb_mo: float
    estimated_disk_gb: float
    is_offline_rd: bool = False


@dataclass(frozen=True)
class PlacementVerdict:
    workload_id: str
    target_node: str
    allowed: bool
    recommended_node: str
    reasons: List[str]


DEFAULT_3NODE_TOPOLOGY: Dict[str, NodeSpec] = {
    "contabo_rd": NodeSpec(
        name="contabo_rd",
        role="R&D / Cross-Compile / Multi-AI Brain",
        vcpu=6,
        ram_mib=12_000,
        disk_gb=200,
        egress_cap_gb_mo=32_000.0,
        monthly_cost_usd=12.0,
        allow_offline_workloads=True,
    ),
    "aws_arm64_prod": NodeSpec(
        name="aws_arm64_prod",
        role="Isolated Lightweight Rust Production Runtime (t4g.medium)",
        vcpu=2,
        ram_mib=3_800,
        disk_gb=30,
        egress_cap_gb_mo=100.0,
        monthly_cost_usd=26.5,
        allow_offline_workloads=False,
    ),
    "lightsail_edge": NodeSpec(
        name="lightsail_edge",
        role="Public Multi-Venue Telemetry Radar + VPN (0-Swap)",
        vcpu=2,
        ram_mib=909,
        disk_gb=40,
        egress_cap_gb_mo=1_500.0,
        monthly_cost_usd=5.0,
        allow_offline_workloads=False,
    ),
}


def audit_workload_placement(
    req: WorkloadRequest,
    topology: Dict[str, NodeSpec] = DEFAULT_3NODE_TOPOLOGY,
    ram_safety_ratio: float = 0.45,
    egress_safety_ratio: float = 0.85,
) -> PlacementVerdict:
    """AI Metered-Rejection guard: block workloads that risk OOM or egress overage."""
    node = topology[req.target_node]
    reasons: List[str] = []

    if req.is_offline_rd and not node.allow_offline_workloads:
        reasons.append(
            f"Offline R&D/replay workload forbidden on '{node.name}' ({node.role}); offload to 'contabo_rd'."
        )

    max_safe_rss = node.ram_mib * ram_safety_ratio
    if req.estimated_peak_rss_mib > max_safe_rss:
        reasons.append(
            f"Peak RSS {req.estimated_peak_rss_mib:.1f} MiB exceeds safe budget "
            f"{max_safe_rss:.1f} MiB ({ram_safety_ratio:.0%} of {node.ram_mib} MiB)."
        )

    max_safe_egress = node.egress_cap_gb_mo * egress_safety_ratio
    if req.estimated_egress_gb_mo > max_safe_egress:
        reasons.append(
            f"Projected egress {req.estimated_egress_gb_mo:.1f} GB/mo exceeds quota guard "
            f"{max_safe_egress:.1f} GB/mo (cap {node.egress_cap_gb_mo:.0f} GB/mo)."
        )

    if req.estimated_disk_gb > node.disk_gb * 0.5:
        reasons.append(
            f"Disk footprint {req.estimated_disk_gb:.1f} GB exceeds 50% of {node.disk_gb} GB volume."
        )

    if reasons:
        recommended = "contabo_rd" if req.estimated_egress_gb_mo <= 30_000 else "REJECT_OR_REDESIGN"
        return PlacementVerdict(
            workload_id=req.workload_id,
            target_node=req.target_node,
            allowed=False,
            recommended_node=recommended,
            reasons=reasons,
        )

    return PlacementVerdict(
        workload_id=req.workload_id,
        target_node=req.target_node,
        allowed=True,
        recommended_node=req.target_node,
        reasons=[
            f"Passed metered checks on '{node.name}' "
            f"(RSS {req.estimated_peak_rss_mib:.1f}/{max_safe_rss:.1f} MiB, "
            f"Egress {req.estimated_egress_gb_mo:.1f}/{max_safe_egress:.1f} GB/mo)."
        ],
    )


def compare_monthly_cloud_cost(
    monolithic_aws_compute_usd: float = 148.0,
    monolithic_aws_ebs_usd: float = 24.0,
    monolithic_aws_egress_usd: float = 45.0,
    topology: Dict[str, NodeSpec] = DEFAULT_3NODE_TOPOLOGY,
) -> Dict[str, float]:
    """Compare monolithic AWS deployment vs AI-optimized 3-node heterogeneous fleet."""
    monolithic_total = monolithic_aws_compute_usd + monolithic_aws_ebs_usd + monolithic_aws_egress_usd
    tiered_total = sum(n.monthly_cost_usd for n in topology.values())
    savings_usd = monolithic_total - tiered_total
    savings_pct = (savings_usd / monolithic_total) * 100.0 if monolithic_total > 0 else 0.0
    return {
        "monolithic_monthly_usd": round(monolithic_total, 2),
        "tiered_3node_monthly_usd": round(tiered_total, 2),
        "monthly_savings_usd": round(savings_usd, 2),
        "annual_savings_usd": round(savings_usd * 12.0, 2),
        "savings_pct": round(savings_pct, 1),
    }


def evaluate_quota_guard(used_gb: float, cap_gb: float = 1500.0) -> Tuple[str, float]:
    """Evaluate VPN/egress quota guard state."""
    pct = (used_gb / cap_gb) * 100.0 if cap_gb > 0 else 100.0
    if pct >= 95.0:
        return "HARD_CUTOFF", round(pct, 2)
    if pct >= 80.0:
        return "WARN_THROTTLE", round(pct, 2)
    return "NORMAL", round(pct, 2)
