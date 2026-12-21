//! Pure plug-in boundary traits for the R302 Framework Skeleton.
//!
//! Architectural boundary guarantee:
//! - Defines ONLY abstract lifecycle traits (`TelemetryEvent`, `PluginDecision`,
//!   `DecisionPlugin`, `ExecutionSink`).
//! - Ships ONLY `NoOpPlugin` and `DryRunAuditSink` for framework testing.
//! - Contains ZERO coin selection, signal generation, or exchange order logic.

/// Abstract immutable telemetry heartbeat delivered to plugins.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct TelemetryEvent {
    pub tick_id: u64,
    pub timestamp_ms: u64,
    pub healthy_feed: bool,
}

/// Abstract high-level intent emitted by a pluggable module (no order parameters).
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum PluginIntent {
    NoAction,
    RecordHeartbeat { tick_id: u64, note: String },
}

/// Plug-in trait for user-provided decision modules.
/// Users attach private implementations out-of-tree; this open framework provides `NoOpPlugin`.
pub trait DecisionPlugin {
    fn plugin_id(&self) -> &str;
    fn is_ready(&self) -> bool;
    fn on_tick(&mut self, event: &TelemetryEvent) -> PluginIntent;
}

/// Plug-in trait for an abstract execution / audit sink.
pub trait ExecutionSink {
    fn handle_intent(&mut self, plugin_id: &str, intent: &PluginIntent) -> Result<String, String>;
}

/// Built-in reference no-op plugin (zero trading or selection logic).
#[derive(Debug, Default)]
pub struct NoOpPlugin {
    id: String,
    ticks_seen: u64,
}

impl NoOpPlugin {
    pub fn new(id: impl Into<String>) -> Self {
        Self {
            id: id.into(),
            ticks_seen: 0,
        }
    }

    pub fn ticks_seen(&self) -> u64 {
        self.ticks_seen
    }
}

impl DecisionPlugin for NoOpPlugin {
    fn plugin_id(&self) -> &str {
        &self.id
    }

    fn is_ready(&self) -> bool {
        true
    }

    fn on_tick(&mut self, event: &TelemetryEvent) -> PluginIntent {
        self.ticks_seen += 1;
        if event.healthy_feed {
            PluginIntent::RecordHeartbeat {
                tick_id: event.tick_id,
                note: format!("plugin={} ok", self.id),
            }
        } else {
            PluginIntent::NoAction
        }
    }
}

/// Built-in dry-run audit sink that logs intents purely in memory (zero external I/O).
#[derive(Debug, Default)]
pub struct DryRunAuditSink {
    records: Vec<String>,
}

impl DryRunAuditSink {
    pub fn records(&self) -> &[String] {
        &self.records
    }
}

impl ExecutionSink for DryRunAuditSink {
    fn handle_intent(&mut self, plugin_id: &str, intent: &PluginIntent) -> Result<String, String> {
        let entry = match intent {
            PluginIntent::NoAction => format!("{plugin_id}:no_action"),
            PluginIntent::RecordHeartbeat { tick_id, note } => {
                format!("{plugin_id}:tick={tick_id}:{note}")
            }
        };
        self.records.push(entry.clone());
        Ok(entry)
    }
}
