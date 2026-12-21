# R302 Multi-AI Governance & Cloud FinOps Framework

> **多 AI 協作自治維運、跨模型配額備援、三節點 VPS 省費治理與高可靠 Rust 執行骨架**
>
> [![Demo Video (YouTube)](https://img.shields.io/badge/YouTube-3min%20Demo%20Video-red?logo=youtube)](https://youtu.be/z2pR6XYlD98)
> [![Live Proof & Mini-Game](https://img.shields.io/badge/Live%20Proof%20%26%20Game-live.101054.win-10b981)](https://live.101054.win/)
> [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/101054qq/r302-multi-ai-framework/blob/main/notebooks/R302_Multi_AI_Framework_Demo.ipynb)
> [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

> **安全與開源邊界聲明（Security & Scope Notice）**  
> 本專案為**純系統基礎架構開源版本**，專注於多 AI 代理協作治理、雲端 VPS 成本優化（FinOps）與高可靠執行骨架設計，完全不含任何商業應用邏輯、API 金鑰或私密主機資訊；Rust 骨架僅提供純介面 Trait、確定性安全防線與 `NoOp` 測試替身。

---

## 專案亮點

1. **多模型協作對抗審查（Gemini + Claude / OpenAI Codex）**
   - **主治理與稽核官（Google Gemini via Antigravity CLI）**：每小時執行唯讀健康稽核、跨節點狀態同步，並於每日 `08:00` 產出「結論先行」人類拍板決策清單。
   - **雙備援工程師夥伴（Anthropic Claude Code CLI / OpenAI Codex CLI）**：24/7 常駐執行 `Captain Supervisor` 與 `R&D Worker` 佇列任務；透過 [`brain/partner_provider.py`](brain/partner_provider.py) 與 [`brain/switch_partner_provider.sh`](brain/switch_partner_provider.sh) 支援零停機熱切換。
2. **兩層式風險權限分級（Two-Tier Governance）**
   - **Tier 1（核心實盤／硬風險上限）**：強制 **Human-in-the-Loop**，AI 僅能離線驗證與提案，絕不允許自動部署。
   - **Tier 2（低風險有界模組）**：須同時滿足「100% 單元測試＋靜態檢查 0 警告＋離線沙盒冒煙與資源水位驗證通過＋雙 AI `JOINT AGREE`＋原狀備份與回滾計畫」才放行。
3. **AI 驅動三節點 VPS 省費架構（日費從 \$3.00 降至 \$0.27，實省 91%！）**
   - 將重運算（編譯／離線驗證／雙 AI）、輕量隔離執行（ARM64 Graviton2）、邊緣公開遙測雷達拆分至三台異質節點，並由 AI 實作**「計量拒絕（Metered Rejection）」**、**1.5 TB 流量配額守門員**與**磁碟自動清理排程**，成功把雲端日費從 **\$3.00/天（\$90/月）** 壓降至 **\$0.27/天（\$8.1/月，省 91%）**。詳見 [`docs/VPS_FINOPS_COST_SAVING.md`](docs/VPS_FINOPS_COST_SAVING.md)。
4. **雙向自適應 AI 配額調速（Adaptive Cadence Ladder）**
   - 偵測任一模型限流（HTTP 429 / usage limit）時自動沿 `[2h → 4h → 6h → 8h → 12h]` 降速進入精簡 `CONSERVE` 模式，連續 3 次乾淨週期自動回升 `AMPLE`，避免 Token 浪費與排程中斷。
5. **高可靠 Rust 執行骨架（Pure Infrastructure Skeleton）**
   - 提供 `ClockGuard`（時鐘偏移防護）、`KillSwitch`（硬上限熔斷狀態機）、`AuditLedger`（防竄改雜湊鏈帳本＋快照續跑）、`IntegrityAuditor`（唯讀健康稽核）及純 Plug-in Trait 介面。

---

## 系統整體架構

```mermaid
flowchart TB
    Human["人類決策者 (每日 08:00 拍板 Tier-1 與硬風控上限)"]

    subgraph NodeA["Node A: 高性價比研發節點 (Contabo 6 vCPU / 12 GiB)"]
        Gemini["Google Gemini (Antigravity CLI)\n每小時唯讀稽核 + 08:00 晨報"]
        Partner["Partner AI (Claude Code / OpenAI Codex)\n24/7 Captain Supervisor + R&D Worker"]
        Board["雙 AI 協作看板 & 兩層治理閘門\n(對抗式審查與硬證據把關)"]
        Budget["Adaptive Budget Engine\n(2h->4h->6h->8h->12h 自適應調速)"]
        Build["ARM64 交叉編譯 & 離線驗證沙盒"]
        Gemini <--> Board
        Partner <--> Board
        Budget -.調速/切換.-> Partner
    end

    subgraph NodeB["Node B: 隔離實盤執行節點 (AWS ARM64 t4g.medium)"]
        Rust["Rust 輕量執行骨架\n(ClockGuard / KillSwitch / Hash-Chain Ledger)"]
        ROAudit["唯讀完整性稽核腳本\n(零離線負載 / 零未授權寫入)"]
    end

    subgraph NodeC["Node C: 邊緣公開情資節點 (Lightsail 909 MiB / 1.5 TB)"]
        Radar["公開遙測雷達 + WireGuard VPN"]
        Guard["Quota Guard (1.5 TB 熔斷) + Janitor (14d/2GB)"]
    end

    Board -- "Tier-1 / 硬上限升級" --> Human
    Gemini -- "SSH 唯讀健康稽核" --> ROAudit
    Build -- "簽核後原子部署 + 備份" --> Rust
    NodeC -- "定期同步去敏遙測" --> NodeA
```

---

## 專案目錄結構

```text
r302-multi-ai-framework/
├── brain/                              # 多 AI 協作大腦與雲端省費稽核 (Python + Shell)
│   ├── partner_provider.py             # Claude Code / OpenAI Codex 雙供應商抽象與統一限流偵測
│   ├── adaptive_budget.py              # 雙向自適應配額調速狀態機＋原子寫檔
│   ├── governance_engine.py            # 兩層治理與雙 AI 對抗式提案審核閘門
│   ├── vps_finops_auditor.py           # AI 驅動三節點 VPS 省費計量拒絕與流量守門員
│   ├── captain_supervisor.py           # 24/7 排程監控守護行程（支援 --dry-run）
│   ├── rd_worker.py                    # 24/7 任務佇列工作守護行程
│   ├── switch_partner_provider.sh      # 零停機熱切換腳本（Claude <-> Codex）
│   ├── hourly_sync.example.sh          # Gemini 每小時唯讀稽核 Cron 範本（含 flock 防重入）
│   └── morning_briefing.example.sh     # 每日 08:00 結論先行決策簡報範本
├── rust-skeleton/                      # 純框架 Rust 執行骨架（核心安全不變量與純介面 Trait）
│   └── crates/
│       ├── framework-core/             # ClockGuard、KillSwitch、防竄改 AuditLedger
│       ├── framework-traits/           # 純 Plug-in Trait 介面＋NoOp 測試替身
│       └── framework-runtime/          # 唯讀 IntegrityAuditor＋快照續跑確定性測試
├── notebooks/
│   └── R302_Multi_AI_Framework_Demo.ipynb  # 一鍵免金鑰 Google Colab 互動展示與視覺化圖表
├── config/                             # 去敏設定檔範本（配額、治理規則、三節點拓撲）
├── tests/test_framework.py             # Python 自動化單元測試套件
├── docs/                               # 架構文件、VPS 省費解析、協作看板範本、3 分鐘影片講稿
├── presentation/                       # 專案簡報 PDF 與可重現簡報生成腳本
└── scripts/push_to_github.sh           # 一鍵推送到個人 GitHub Repository 輔助腳本
```

---

## 快速開始（Quickstart）

### 1. 執行 Python 治理與 FinOps 測試
```bash
pytest -v tests/test_framework.py
```

### 2. 編譯並驗證 Rust 執行骨架（確定性快照回復＋唯讀稽核）
```bash
cd rust-skeleton
cargo test --workspace
```

### 3. 一鍵在 Google Colab 互動體驗（無需任何 API 金鑰）
直接點選上方 **Open in Colab** 徽章，或開啟 [`notebooks/R302_Multi_AI_Framework_Demo.ipynb`](notebooks/R302_Multi_AI_Framework_Demo.ipynb)，即可於瀏覽器內互動驗證：
- 雙 AI 自適應配額調速梯與跨模型切換模擬
- 兩層治理與雙 AI 程式碼／設定變更審查閘門
- AI 三節點 VPS 省費（FinOps）與計量拒絕（Metered Rejection）模擬與成本圖表

---

## 實務驗證成效（去敏架構指標）

| 指標項目 | 實測表現 |
| :--- | :--- |
| 雲端 VPS 日費優化（AI FinOps） | **\$3.00/天 → \$0.27/天（實省 91.0%，月費 \$90 → \$8.1）** |
| 邊緣節點流量配額使用率 | **96.25 / 1,500 GB（6.42%，Guard: NORMAL）** |
| 實盤隔離節點穩定度 | **ARM64 `t4g.medium` 長期零重啟（`NRestarts = 0`），RAM `1.7 / 3.7 GB`** |
| 系統時鐘同步精度 | **Chrony `< 2 µs`（遠低於 `50 ms` 安全防線）** |
| 自動化檢核品質門檻 | **單元測試 100% PASS ＋ 靜態分析 `clippy` 0 警告** |
