# R302 多 AI 協作治理與執行骨架架構說明

本文件詳細說明本框架的核心設計理念、角色切分與安全不變量。本專案嚴格維持「純基礎設施框架」邊界，專注於多 AI 代理協作治理、配額備援、雲端省費與高可靠執行骨架。

## 1. 為什麼需要「多 AI 協作＋雙層治理」？

在自動化系統的長期維運實務中，單一 AI 模型或無約束的自主代理容易面臨四個結構性風險：
1. **單一模型確認偏誤（Confirmation Bias）**：單一 LLM 審查自己生成的修補或設定變更時，容易遺漏邊界條件或系統資源衝擊。
2. **配額中斷（Rate-Limit Lockout）**：24/7 常駐工作流若綁死單一廠商配額，遇限流即停擺。
3. **權限過度集中（Blast Radius）**：若讓 AI 直接修改核心正式環境或調整硬安全上限，一次誤判即可能造成服務異常。
4. **雲端成本失控（Cloud Cost Creep）**：把重型編譯、離線驗證與 24/7 代理全放在高單價雲端主機上，會造成數倍以上的無效開銷。

## 2. 四層解耦架構

| 層級 | 職責 | 技術實作 |
| :--- | :--- | :--- |
| **L1：多 AI 治理大腦層** | 唯讀健康稽核、跨模型交叉審查、每日 08:00 決策簡報、配額自適應調速 | Gemini (Antigravity CLI) + Claude Code / Codex CLI (`brain/`) |
| **L2：兩層權限與工程閘門** | 強制區分 Tier-1（人類拍板）與 Tier-2（雙 AI 共識＋測試／沙盒全過） | `governance_engine.py` + `collab_board.md` |
| **L3：雲端 FinOps 資源隔離層** | 三節點異質分工、AI 計量拒絕、1.5 TB 流量守門員與磁碟清理排程 | `vps_finops_auditor.py` + `node_topology.example.toml` |
| **L4：高可靠 Rust 執行骨架** | 時鐘防護、硬上限熔斷、防竄改雜湊鏈帳本、純 Trait 外掛邊界 | `rust-skeleton/` (`framework-core`, `framework-traits`, `framework-runtime`) |

## 3. 核心安全不變量（Invariants）

- **Read-Only First**：每小時巡檢對正式節點僅允許唯讀探針（`audit`），任何未簽核寫入一律禁止。
- **Crash-Safe Atomic State**：所有 JSON 策略檔與守護行程狀態均採用 `tempfile + os.replace` 原子替換，並於 cron 排程層以 `flock` 防止重入競爭。
- **Deterministic Snapshot Recovery**：Rust `AuditLedger` 透過雜湊鏈與快照續跑確保重啟後狀態與連續執行逐位元組一致。
- **Clean Plug-in Boundary**：`DecisionPlugin` 與 `ExecutionSink` 僅定義生命週期契約，業務邏輯與系統框架徹底解耦。
