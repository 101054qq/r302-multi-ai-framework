//! Deterministic Dry-Run Runtime & Read-Only Integrity Auditor.
//!
//! Demonstrates how the isolated production runtime verifies clock health,
//! hard risk ceilings, tamper-evident ledger integrity, and fast snapshot recovery
//! without coupling to any specific strategy or exchange logic.

use framework_core::{AuditLedger, ClockGuard, KillSwitch, LedgerSnapshot};
use framework_traits::{DecisionPlugin, ExecutionSink, TelemetryEvent};

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum AuditVerdict {
    Pass,
    Fail(Vec<String>),
}

/// Read-only integrity auditor modeled after the hourly production health probe.
pub struct IntegrityAuditor;

impl IntegrityAuditor {
    pub fn audit(
        clock: &ClockGuard,
        kill_switch: &KillSwitch,
        ledger: &AuditLedger,
        plugins_ready: bool,
        disk_used_pct: u8,
    ) -> AuditVerdict {
        let mut failures = Vec::new();
        if !clock.is_healthy() {
            failures.push(format!("clock_unhealthy:offset={}ms", clock.offset_ms()));
        }
        if kill_switch.is_tripped() {
            failures.push(format!(
                "kill_switch_tripped:{}",
                kill_switch.reason().unwrap_or("unknown")
            ));
        }
        if !ledger.verify_chain() {
            failures.push("ledger_hash_chain_corrupted".to_string());
        }
        if !plugins_ready {
            failures.push("plugins_not_ready".to_string());
        }
        if disk_used_pct >= 85 {
            failures.push(format!("disk_high:{disk_used_pct}%"));
        }

        if failures.is_empty() {
            AuditVerdict::Pass
        } else {
            AuditVerdict::Fail(failures)
        }
    }
}

/// Deterministic lifecycle harness binding traits + core safety guards.
pub struct FrameworkRuntime<P: DecisionPlugin, S: ExecutionSink> {
    pub plugin: P,
    pub sink: S,
    pub clock: ClockGuard,
    pub kill_switch: KillSwitch,
    pub ledger: AuditLedger,
}

impl<P: DecisionPlugin, S: ExecutionSink> FrameworkRuntime<P, S> {
    pub fn new(plugin: P, sink: S, clock: ClockGuard, kill_switch: KillSwitch) -> Self {
        Self {
            plugin,
            sink,
            clock,
            kill_switch,
            ledger: AuditLedger::new(),
        }
    }

    pub fn from_snapshot(
        plugin: P,
        sink: S,
        clock: ClockGuard,
        kill_switch: KillSwitch,
        snap: &LedgerSnapshot,
    ) -> Self {
        Self {
            plugin,
            sink,
            clock,
            kill_switch,
            ledger: AuditLedger::from_snapshot(snap),
        }
    }

    /// Process one telemetry tick under strict clock + kill-switch guards.
    pub fn step(&mut self, event: &TelemetryEvent) -> Result<String, String> {
        if !self.clock.is_healthy() {
            let msg = format!("blocked:clock_drift:tick={}", event.tick_id);
            self.ledger.append(msg.clone());
            return Err(msg);
        }
        if self.kill_switch.is_tripped() {
            let msg = format!("blocked:kill_switch:tick={}", event.tick_id);
            self.ledger.append(msg.clone());
            return Err(msg);
        }

        let intent = self.plugin.on_tick(event);
        let outcome = self.sink.handle_intent(self.plugin.plugin_id(), &intent)?;
        self.ledger.append(outcome.clone());
        Ok(outcome)
    }

    pub fn read_only_audit(&self, disk_used_pct: u8) -> AuditVerdict {
        IntegrityAuditor::audit(
            &self.clock,
            &self.kill_switch,
            &self.ledger,
            self.plugin.is_ready(),
            disk_used_pct,
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use framework_traits::{DryRunAuditSink, NoOpPlugin};

    #[test]
    fn restart_from_snapshot_matches_uninterrupted_hash() {
        let ticks: Vec<TelemetryEvent> = (1..=6)
            .map(|i| TelemetryEvent {
                tick_id: i,
                timestamp_ms: i * 1_000,
                healthy_feed: true,
            })
            .collect();

        // Uninterrupted run
        let mut full = FrameworkRuntime::new(
            NoOpPlugin::new("stub-alpha"),
            DryRunAuditSink::default(),
            ClockGuard::new(50, 5_000),
            KillSwitch::new(35.0, 3),
        );
        for t in &ticks {
            full.step(t).expect("healthy step");
        }
        assert_eq!(full.read_only_audit(55), AuditVerdict::Pass);

        // Split run with snapshot + restart at tick 3
        let mut part1 = FrameworkRuntime::new(
            NoOpPlugin::new("stub-alpha"),
            DryRunAuditSink::default(),
            ClockGuard::new(50, 5_000),
            KillSwitch::new(35.0, 3),
        );
        for t in &ticks[..3] {
            part1.step(t).expect("part1 step");
        }
        let snap = part1.ledger.snapshot();

        let mut part2 = FrameworkRuntime::from_snapshot(
            NoOpPlugin::new("stub-alpha"),
            DryRunAuditSink::default(),
            ClockGuard::new(50, 5_000),
            KillSwitch::new(35.0, 3),
            &snap,
        );
        for t in &ticks[3..] {
            part2.step(t).expect("part2 step");
        }

        assert_eq!(full.ledger.snapshot(), part2.ledger.snapshot());
        assert_eq!(part2.read_only_audit(55), AuditVerdict::Pass);
    }

    #[test]
    fn runtime_blocks_on_clock_drift_and_auditor_flags_fail() {
        let mut rt = FrameworkRuntime::new(
            NoOpPlugin::new("stub-beta"),
            DryRunAuditSink::default(),
            ClockGuard::new(50, 5_000),
            KillSwitch::new(35.0, 3),
        );
        rt.clock.update(120, 100); // > 50ms drift
        let ev = TelemetryEvent {
            tick_id: 1,
            timestamp_ms: 1_000,
            healthy_feed: true,
        };
        assert!(rt.step(&ev).is_err());
        match rt.read_only_audit(55) {
            AuditVerdict::Fail(reasons) => {
                assert!(reasons.iter().any(|r| r.starts_with("clock_unhealthy")));
            }
            AuditVerdict::Pass => panic!("expected audit failure on clock drift"),
        }
    }
}
