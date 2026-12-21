//! Strategy-agnostic core safety & reliability primitives for the R302 Framework Skeleton.
//!
//! Intentionally contains ZERO coin-selection, alpha-signal, or exchange order-execution logic.

/// Monitors system clock accuracy (e.g., AWS Chrony offset) before permitting runtime actions.
#[derive(Debug, Clone, PartialEq)]
pub struct ClockGuard {
    pub max_offset_ms: i64,
    pub max_age_ms: u64,
    last_offset_ms: i64,
    last_sync_age_ms: u64,
}

impl ClockGuard {
    pub fn new(max_offset_ms: i64, max_age_ms: u64) -> Self {
        Self {
            max_offset_ms,
            max_age_ms,
            last_offset_ms: 0,
            last_sync_age_ms: 0,
        }
    }

    pub fn update(&mut self, offset_ms: i64, sync_age_ms: u64) {
        self.last_offset_ms = offset_ms;
        self.last_sync_age_ms = sync_age_ms;
    }

    pub fn is_healthy(&self) -> bool {
        self.last_offset_ms.abs() <= self.max_offset_ms && self.last_sync_age_ms <= self.max_age_ms
    }

    pub fn offset_ms(&self) -> i64 {
        self.last_offset_ms
    }
}

/// Hard risk-ceiling circuit breaker (Kill Switch).
/// Operates purely on abstract risk units; decoupled from any specific market or order logic.
#[derive(Debug, Clone, PartialEq)]
pub struct KillSwitch {
    pub max_daily_budget_loss: f64,
    pub max_consecutive_faults: u32,
    daily_net_units: f64,
    consecutive_faults: u32,
    tripped: bool,
    trip_reason: Option<String>,
}

impl KillSwitch {
    pub fn new(max_daily_budget_loss: f64, max_consecutive_faults: u32) -> Self {
        Self {
            max_daily_budget_loss: max_daily_budget_loss.abs(),
            max_consecutive_faults,
            daily_net_units: 0.0,
            consecutive_faults: 0,
            tripped: false,
            trip_reason: None,
        }
    }

    pub fn record_outcome(&mut self, net_units: f64, is_fault: bool) {
        if self.tripped {
            return;
        }
        self.daily_net_units += net_units;
        if is_fault {
            self.consecutive_faults += 1;
        } else {
            self.consecutive_faults = 0;
        }

        if self.daily_net_units <= -self.max_daily_budget_loss {
            self.trip(format!(
                "Daily budget ceiling breached: {:.2} <= -{:.2}",
                self.daily_net_units, self.max_daily_budget_loss
            ));
        } else if self.consecutive_faults >= self.max_consecutive_faults {
            self.trip(format!(
                "Consecutive fault ceiling reached: {} >= {}",
                self.consecutive_faults, self.max_consecutive_faults
            ));
        }
    }

    pub fn trip(&mut self, reason: impl Into<String>) {
        self.tripped = true;
        self.trip_reason = Some(reason.into());
    }

    pub fn is_tripped(&self) -> bool {
        self.tripped
    }

    pub fn reason(&self) -> Option<&str> {
        self.trip_reason.as_deref()
    }

    pub fn remaining_headroom(&self) -> f64 {
        (self.max_daily_budget_loss + self.daily_net_units).max(0.0)
    }

    pub fn reset_new_day(&mut self) {
        self.daily_net_units = 0.0;
        self.consecutive_faults = 0;
        self.tripped = false;
        self.trip_reason = None;
    }
}

/// Deterministic FNV-1a 64-bit hash used for tamper-evident ledger chaining (zero external deps).
pub fn fnv1a_64(prev_hash: u64, seq: u64, payload: &str) -> u64 {
    let mut hash: u64 = 0xcbf29ce484222325 ^ prev_hash;
    for b in seq.to_le_bytes() {
        hash ^= b as u64;
        hash = hash.wrapping_mul(0x100000001b3);
    }
    for b in payload.as_bytes() {
        hash ^= *b as u64;
        hash = hash.wrapping_mul(0x100000001b3);
    }
    hash
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct LedgerEntry {
    pub seq: u64,
    pub payload: String,
    pub prev_hash: u64,
    pub entry_hash: u64,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct LedgerSnapshot {
    pub last_seq: u64,
    pub tip_hash: u64,
}

/// Append-only hash-chained audit ledger supporting fast snapshot + tail recovery.
#[derive(Debug, Clone, Default)]
pub struct AuditLedger {
    entries: Vec<LedgerEntry>,
    base_seq: u64,
    base_hash: u64,
}

impl AuditLedger {
    pub fn new() -> Self {
        Self {
            entries: Vec::new(),
            base_seq: 0,
            base_hash: 0,
        }
    }

    pub fn from_snapshot(snap: &LedgerSnapshot) -> Self {
        Self {
            entries: Vec::new(),
            base_seq: snap.last_seq,
            base_hash: snap.tip_hash,
        }
    }

    pub fn append(&mut self, payload: impl Into<String>) -> &LedgerEntry {
        let payload = payload.into();
        let (prev_seq, prev_hash) = self.entries.last().map_or(
            (self.base_seq, self.base_hash),
            |e| (e.seq, e.entry_hash),
        );
        let seq = prev_seq + 1;
        let entry_hash = fnv1a_64(prev_hash, seq, &payload);
        self.entries.push(LedgerEntry {
            seq,
            payload,
            prev_hash,
            entry_hash,
        });
        self.entries.last().expect("just pushed")
    }

    pub fn snapshot(&self) -> LedgerSnapshot {
        self.entries.last().map_or(
            LedgerSnapshot {
                last_seq: self.base_seq,
                tip_hash: self.base_hash,
            },
            |e| LedgerSnapshot {
                last_seq: e.seq,
                tip_hash: e.entry_hash,
            },
        )
    }

    pub fn verify_chain(&self) -> bool {
        let mut expected_prev = self.base_hash;
        let mut expected_seq = self.base_seq;
        for entry in &self.entries {
            expected_seq += 1;
            if entry.seq != expected_seq || entry.prev_hash != expected_prev {
                return false;
            }
            if fnv1a_64(entry.prev_hash, entry.seq, &entry.payload) != entry.entry_hash {
                return false;
            }
            expected_prev = entry.entry_hash;
        }
        true
    }

    pub fn len(&self) -> usize {
        self.entries.len()
    }

    pub fn is_empty(&self) -> bool {
        self.entries.is_empty()
    }

    pub fn entries(&self) -> &[LedgerEntry] {
        &self.entries
    }

    #[cfg(test)]
    pub fn tamper_for_test(&mut self, idx: usize, new_payload: &str) {
        self.entries[idx].payload = new_payload.to_string();
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn clock_guard_enforces_offset_and_freshness() {
        let mut cg = ClockGuard::new(50, 5_000);
        cg.update(2, 100);
        assert!(cg.is_healthy());
        cg.update(-51, 100);
        assert!(!cg.is_healthy());
        cg.update(1, 5_001);
        assert!(!cg.is_healthy());
    }

    #[test]
    fn kill_switch_trips_on_ceiling_or_faults() {
        let mut ks = KillSwitch::new(35.0, 3);
        ks.record_outcome(-20.0, false);
        assert!(!ks.is_tripped());
        assert!((ks.remaining_headroom() - 15.0).abs() < 1e-9);
        ks.record_outcome(-16.0, false);
        assert!(ks.is_tripped());

        ks.reset_new_day();
        assert!(!ks.is_tripped());
        ks.record_outcome(0.0, true);
        ks.record_outcome(0.0, true);
        ks.record_outcome(0.0, true);
        assert!(ks.is_tripped());
    }

    #[test]
    fn ledger_snapshot_and_tamper_detection() {
        let mut full = AuditLedger::new();
        full.append("boot:ok");
        full.append("audit:pass");
        let snap = full.snapshot();
        full.append("heartbeat:3");
        full.append("heartbeat:4");
        assert!(full.verify_chain());

        let mut recovered = AuditLedger::from_snapshot(&snap);
        recovered.append("heartbeat:3");
        recovered.append("heartbeat:4");
        assert!(recovered.verify_chain());
        assert_eq!(full.snapshot(), recovered.snapshot());

        recovered.tamper_for_test(0, "heartbeat:tampered");
        assert!(!recovered.verify_chain());
    }
}
