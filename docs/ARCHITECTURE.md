# R302 多 AI 協作治理與執行骨架架構說明

本文件詳細說明本框架的核心設計理念、角色切分與安全不變量。**本文件與專案程式碼均嚴格維持「純框架邊界」，不包含任何商業選幣規則、交易訊號公式或下單執行演算法。**

## 1. 為什麼需要「多 AI 協作＋雙層治理」？

在自動化系統的長期維運實務中，單一 AI 模型或無約束的自主代理容易面臨四個結構性風險：
1. **單一模型盲點與過度擬合（Confirmation Bias / Overfitting）**：單一 LLM 容易為自己的提案找理由，誤將樣本內雜訊當成系統改進。
2. **配額中斷（Rate-Limit Lockout）**：24/7 常駐工作流若綁死單一廠商配額，遇限流即停擺。
3. **權限過度集中（Blast Radius）**：若讓 AI 直接修改核心正式環境或調整硬風險上限，一次幻覺即可能造成不可逆損失。
4. **雲端成本失控（Cloud Cost Creep）**：把重型編譯、離線驗證與 24/7 代理全放在高單價雲端主機上，會造成數倍以上的無效開銷。

## 2. 四層解耦架構

| 層級 | 職責 | 技術實作 |
| :--- | :--- | :--- |
| **L1：多 AI 治理大腦層** | 唯讀健康稽核、對抗式審查、每日 08:00 決策簡報、配額自適應調速 | Gemini (Antigravity CLI) + Claude Code / Codex CLI (`brain/`) |
| **L2：兩層權限與證據閘門** | 強制區分 Tier-1（人類拍板）與 Tier-2（雙 AI 共識＋硬證據） | `governance_engine.py` + `collab_board.md` |
| **L3：雲端 FinOps 資源隔離層** | 三節點異質分工、AI 計量拒絕、1.5 TB 流量守門員與磁碟清理排程 | `vps_finops_auditor.py` + `node_topology.example.toml` |
| **L4：高可靠 Rust 執行骨架** | 時鐘防護、硬上限熔斷、防竄改雜湊鏈帳本、純 Trait 外掛邊界 | `rust-skeleton/` (`framework-core`, `framework-traits`, `framework-runtime`) |

## 3. 核心安全不變量（Invariants）

- **Read-Only First**：每小時巡檢對正式節點僅允許唯讀探針（`audit`），任何未簽核寫入一律禁止。
- **Crash-Safe Atomic State**：所有 JSON 策略檔與守護行程狀態均採用 `tempfile + os.replace` 原子替換，並於 cron 排程層以 `flock` 防止重入競爭。
- **Deterministic Snapshot Recovery**：Rust `AuditLedger` 透過雜湊鏈與快照續跑確保重啟後狀態與連續執行逐位元組一致。
- **Strategy-Agnostic Boundary**：`DecisionPlugin` 與 `ExecutionSink` 僅定義生命週期契約，商業邏輯完全保留於框架外部私有倉庫。
