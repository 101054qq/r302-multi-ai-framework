#!/usr/bin/env python3
"""Build the 12-slide 16:9 Traditional Chinese Assignment Presentation PDF.

Usage:
  python3 build_slides.py
  python3 build_slides.py \
      --youtube "https://youtu.be/YOUR_VIDEO_ID" \
      --github "https://github.com/YOUR_USER/r302-multi-ai-framework"
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import List, Tuple

from reportlab.lib.colors import HexColor
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
OUT_PDF = HERE / "R302_Multi_AI_Framework_Presentation.pdf"

PAGE_W = 13.333 * inch  # 960 pt (16:9 widescreen)
PAGE_H = 7.5 * inch     # 540 pt

# Color Palette (Executive Deep Slate + Ocean Blue + Emerald + Amber)
C_NAVY = HexColor("#0f172a")
C_SLATE = HexColor("#1e293b")
C_MUTED = HexColor("#475569")
C_LIGHT_TEXT = HexColor("#cbd5e1")
C_BG = HexColor("#f8fafc")
C_WHITE = HexColor("#ffffff")
C_BLUE = HexColor("#2563eb")
C_BLUE_BG = HexColor("#eff6ff")
C_EMERALD = HexColor("#059669")
C_EMERALD_BG = HexColor("#ecfdf5")
C_AMBER = HexColor("#d97706")
C_AMBER_BG = HexColor("#fffbeb")
C_PURPLE = HexColor("#7c3aed")
C_PURPLE_BG = HexColor("#f5f3ff")
C_RED = HexColor("#dc2626")
C_RED_BG = HexColor("#fef2f2")
C_BORDER = HexColor("#cbd5e1")

FONT_DIR = Path(
    os.environ.get(
        "R302_FONT_DIR",
        "/home/ubuntu/.gemini/antigravity-cli/brain/b86c7d83-82e3-43cc-a26d-be67f1735e13/scratch/fonts",
    )
)
F_REG = "NotoTC-Reg"
F_BOLD = "NotoTC-Bold"


def register_fonts() -> None:
    reg_path = FONT_DIR / "NotoSansTC-Static-Regular.ttf"
    bold_path = FONT_DIR / "NotoSansTC-Static-Bold.ttf"
    if not reg_path.is_file():
        raise FileNotFoundError(f"Missing static TTF font: {reg_path}")
    pdfmetrics.registerFont(TTFont(F_REG, str(reg_path)))
    pdfmetrics.registerFont(TTFont(F_BOLD, str(bold_path if bold_path.is_file() else reg_path)))


def wrap_text(c: canvas.Canvas, text: str, font: str, size: float, max_w: float) -> List[str]:
    """CJK + ASCII word-aware text wrapper preventing mid-word splits and orphan punctuation."""
    import re
    no_start = set("。，、；：！？）」』】》.,;:!?)%～")
    token_re = re.compile(r"[A-Za-z0-9_./:+$-]+|\s+|.")
    lines: List[str] = []
    for para in text.split("\n"):
        if not para:
            lines.append("")
            continue
        tokens = token_re.findall(para)
        cur = ""
        for tok in tokens:
            cand = cur + tok
            if c.stringWidth(cand, font, size) <= max_w:
                cur = cand
            elif tok in no_start and cur:
                # Attach closing punctuation to current line to avoid orphan punctuation
                lines.append(cur + tok)
                cur = ""
            else:
                if cur:
                    lines.append(cur.rstrip())
                cur = tok.lstrip()
                # If a single very long ASCII token exceeds max_w, split cleanly
                while cur and c.stringWidth(cur, font, size) > max_w:
                    cut = len(cur) - 1
                    while cut > 1 and c.stringWidth(cur[:cut], font, size) > max_w:
                        cut -= 1
                    lines.append(cur[:cut])
                    cur = cur[cut:]
        if cur:
            lines.append(cur.rstrip())
    return lines


def draw_wrapped(
    c: canvas.Canvas,
    x: float,
    y: float,
    text: str,
    font: str,
    size: float,
    max_w: float,
    color=C_SLATE,
    leading: float | None = None,
) -> float:
    c.setFont(font, size)
    c.setFillColor(color)
    step = leading or (size * 1.42)
    for line in wrap_text(c, text, font, size, max_w):
        c.drawString(x, y, line)
        y -= step
    return y


def draw_card(
    c: canvas.Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    bg=C_WHITE,
    border=C_BORDER,
    radius: float = 10,
    accent_color=None,
) -> None:
    c.saveState()
    c.setFillColor(bg)
    c.setStrokeColor(border)
    c.setLineWidth(1.0)
    c.roundRect(x, y, w, h, radius, stroke=1, fill=1)
    if accent_color is not None:
        c.setFillColor(accent_color)
        c.roundRect(x, y + h - 6, w, 6, 3, stroke=0, fill=1)
    c.restoreState()


def draw_slide_chrome(c: canvas.Canvas, slide_no: int, total: int, section_tag: str, title: str, subtitle: str = "") -> None:
    # Background
    c.setFillColor(C_BG)
    c.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
    # Top accent bar
    c.setFillColor(C_NAVY)
    c.rect(0, PAGE_H - 74, PAGE_W, 74, stroke=0, fill=1)
    c.setFillColor(C_BLUE)
    c.rect(0, PAGE_H - 77, PAGE_W, 3, stroke=0, fill=1)

    # Section tag pill
    c.setFillColor(C_BLUE)
    tag_w = max(84, c.stringWidth(section_tag, F_BOLD, 9.5) + 22)
    c.roundRect(36, PAGE_H - 31, tag_w, 18, 9, stroke=0, fill=1)
    c.setFont(F_BOLD, 9.5)
    c.setFillColor(C_WHITE)
    c.drawString(47, PAGE_H - 25.5, section_tag)

    # Title
    c.setFont(F_BOLD, 21)
    c.setFillColor(C_WHITE)
    c.drawString(36, PAGE_H - 59, title)
    if subtitle:
        c.setFont(F_REG, 10.5)
        c.setFillColor(C_LIGHT_TEXT)
        c.drawRightString(PAGE_W - 36, PAGE_H - 56, subtitle)

    # Footer
    c.setStrokeColor(HexColor("#e2e8f0"))
    c.setLineWidth(0.8)
    c.line(36, 30, PAGE_W - 36, 30)
    c.setFont(F_REG, 8.8)
    c.setFillColor(C_MUTED)
    c.drawString(36, 15, "R302 多 AI 協作自治治理與雲端省費框架（純基礎設施開源版）")
    c.drawRightString(PAGE_W - 36, 15, f"{slide_no} / {total}")


def draw_link_card(
    c: canvas.Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    badge: str,
    label: str,
    url: str,
    accent,
) -> None:
    draw_card(c, x, y, w, h, bg=HexColor("#1e293b"), border=accent, radius=10)
    c.setFillColor(accent)
    c.roundRect(x + 11, y + h - 26, c.stringWidth(badge, F_BOLD, 8.2) + 14, 17, 8, stroke=0, fill=1)
    c.setFont(F_BOLD, 8.2)
    c.setFillColor(C_WHITE)
    c.drawString(x + 18, y + h - 20.5, badge)

    c.setFont(F_BOLD, 11.4)
    c.setFillColor(C_WHITE)
    c.drawString(x + 11, y + h - 46, label)

    c.setFont(F_REG, 8.4)
    c.setFillColor(HexColor("#93c5fd"))
    disp = url if len(url) <= 34 else url[:31] + "..."
    c.drawString(x + 11, y + 14, disp)

    if url.startswith("http://") or url.startswith("https://"):
        c.linkURL(url, (x, y, x + w, y + h), relative=0)


def draw_bullet_list(
    c: canvas.Canvas,
    x: float,
    y: float,
    items: List[Tuple[str, str]],
    max_w: float,
    title_size: float = 11.2,
    body_size: float = 10.0,
    gap: float = 10,
    dot_color=C_BLUE,
) -> float:
    for head, desc in items:
        c.setFillColor(dot_color)
        c.circle(x + 4, y + 3.5, 3.2, stroke=0, fill=1)
        y = draw_wrapped(c, x + 14, y, head, F_BOLD, title_size, max_w - 14, C_NAVY, leading=title_size * 1.32)
        if desc:
            y = draw_wrapped(c, x + 14, y - 1, desc, F_REG, body_size, max_w - 14, C_MUTED, leading=body_size * 1.38)
        y -= gap
    return y


def draw_image_fit(c: canvas.Canvas, img_path: Path, x: float, y: float, w: float, h: float, border=C_BORDER) -> None:
    from PIL import Image
    with Image.open(img_path) as im:
        iw, ih = im.size
    scale = min(w / iw, h / ih)
    dw, dh = iw * scale, ih * scale
    dx = x + (w - dw) / 2
    dy = y + (h - dh) / 2
    draw_card(c, dx - 3, dy - 3, dw + 6, dh + 6, bg=C_WHITE, border=border, radius=6)
    c.drawImage(str(img_path), dx, dy, width=dw, height=dh, preserveAspectRatio=True, mask="auto")


def build_pdf(youtube_url: str, github_url: str, colab_url: str, live_url: str, out_pdf: Path = OUT_PDF) -> None:
    register_fonts()
    c = canvas.Canvas(str(out_pdf), pagesize=(PAGE_W, PAGE_H))
    c.setTitle("R302 多 AI 協作自治治理與雲端省費框架 — 專案簡報")
    total = 13

    # ================= SLIDE 1: COVER =================
    c.setFillColor(C_NAVY)
    c.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
    # Subtle geometric accents
    c.setFillColor(HexColor("#172554"))
    c.circle(PAGE_W - 80, PAGE_H - 60, 210, stroke=0, fill=1)
    c.setFillColor(HexColor("#064e3b"))
    c.circle(100, 40, 140, stroke=0, fill=1)
    c.setFillColor(C_BLUE)
    c.rect(0, PAGE_H - 8, PAGE_W, 8, stroke=0, fill=1)

    # Top badge
    c.setFillColor(HexColor("#1d4ed8"))
    c.roundRect(48, PAGE_H - 72, 318, 24, 12, stroke=0, fill=1)
    c.setFont(F_BOLD, 10.5)
    c.setFillColor(C_WHITE)
    c.drawString(62, PAGE_H - 64, "生成式 AI 專題簡報 · Pure Framework Edition")

    # Main Title
    c.setFont(F_BOLD, 34)
    c.setFillColor(C_WHITE)
    c.drawString(48, PAGE_H - 135, "R302 多 AI 協作自治治理")
    c.drawString(48, PAGE_H - 180, "與雲端 VPS 省費框架")

    draw_wrapped(
        c, 48, PAGE_H - 220,
        "多模型交叉審查、跨供應商配額自適應備援、\n"
        "AI 驅動三節點雲端 FinOps（日費 $3.00 → $0.27，省 91%）與高可靠 Rust 執行骨架",
        F_REG, 14, 720, C_LIGHT_TEXT, leading=22,
    )

    # Security boundary badge
    c.setFillColor(HexColor("#065f46"))
    c.roundRect(48, PAGE_H - 292, 520, 28, 6, stroke=0, fill=1)
    c.setFont(F_BOLD, 10.5)
    c.setFillColor(HexColor("#a7f3d0"))
    c.drawString(62, PAGE_H - 282, "純基礎設施框架開源版 · 模組化 Trait 解耦 · 零金鑰可重現驗證")

    # 4 Resource Link Cards on Cover Page (YouTube + Live Demo + GitHub + Colab)
    card_w = 207
    card_h = 98
    gap = 12
    y_links = 104
    draw_link_card(c, 48, y_links, card_w, card_h, "必附 Demo 影片（3 分鐘內）", "YouTube 專案介紹影片", youtube_url, C_RED)
    draw_link_card(c, 48 + (card_w + gap), y_links, card_w, card_h, "免登入即時證明＆小遊戲", "線上實作展示網站", live_url, C_AMBER)
    draw_link_card(c, 48 + (card_w + gap) * 2, y_links, card_w, card_h, "開源純框架倉庫", "GitHub Repository", github_url, C_BLUE)
    draw_link_card(c, 48 + (card_w + gap) * 3, y_links, card_w, card_h, "一鍵免金鑰互動實作", "Google Colab Notebook", colab_url, C_EMERALD)

    # Bottom KPI Strip
    kpis = [
        ("3 節點", "異質雲端隔離架構"),
        ("省 91%", "日費 $3.00 → $0.27"),
        ("0 次", "未授權正式環境異動"),
        ("100%", "測試與靜態分析通過"),
    ]
    for i, (val, lbl) in enumerate(kpis):
        kx = 48 + i * 222
        c.setFont(F_BOLD, 17)
        c.setFillColor(HexColor("#60a5fa") if i % 2 == 0 else HexColor("#34d399"))
        c.drawString(kx, 54, val)
        c.setFont(F_REG, 9.5)
        c.setFillColor(C_LIGHT_TEXT)
        c.drawString(kx, 37, lbl)

    c.showPage()

    # ================= SLIDE 2: MODELS USED =================
    draw_slide_chrome(c, 2, total, "內容一 · 模型介紹", "多模型協作架構：為什麼不依賴單一 LLM？", "Gemini + Claude Code / OpenAI Codex")

    # Left Card: Primary Model (Gemini)
    draw_card(c, 36, 195, 430, 245, bg=C_WHITE, border=C_BLUE, accent_color=C_BLUE)
    c.setFont(F_BOLD, 15)
    c.setFillColor(C_BLUE)
    c.drawString(54, 412, "主審查與總監控官：Google Gemini")
    c.setFont(F_REG, 10)
    c.setFillColor(C_MUTED)
    c.drawString(54, 393, "透過 Antigravity CLI（agy）排程驅動 · 長脈絡分析與跨節點稽核")
    draw_bullet_list(c, 54, 364, [
        ("每小時唯讀完整性稽核（:20 Cron）", "跨節點巡檢健康狀態、時鐘誤差、磁碟水位與流量配額，嚴格唯讀不寫入。"),
        ("每日 08:00 結論先行決策簡報", "自動濃縮過夜動態，僅將「Tier-1／硬上限／雙 AI 分歧」提報人類拍板。"),
        ("獨立交叉審查官（Peer Reviewer）", "專門挑戰夥伴模型假設，檢核測試覆蓋、靜態分析警告與資源水位邊界。"),
    ], 394, title_size=10.8, body_size=9.5, gap=10, dot_color=C_BLUE)

    # Right Card: Partner Models (Claude + Codex)
    draw_card(c, 494, 195, 430, 245, bg=C_WHITE, border=C_PURPLE, accent_color=C_PURPLE)
    c.setFont(F_BOLD, 15)
    c.setFillColor(C_PURPLE)
    c.drawString(512, 412, "雙備援工程師：Claude Code / OpenAI Codex")
    c.setFont(F_REG, 10)
    c.setFillColor(C_MUTED)
    c.drawString(512, 393, "透過 partner_provider.py 統一抽象 · 24/7 常駐雙守護行程")
    draw_bullet_list(c, 512, 364, [
        ("Captain Supervisor（自適應定期稽核）", "依配額梯 2h–12h 排程檢視系統異常、撰寫鑑識報告與提出修補草案。"),
        ("R&D Worker（優先權任務佇列）", "在 AMPLE 狀態下於離線沙盒執行單元測試、clippy 與資源水位冒煙驗證。"),
        ("跨廠商零停機熱切換（Failover）", "一鍵於 Anthropic Claude 與 OpenAI Codex 之間切換，徹底解決單一廠商限流斷線。"),
    ], 394, title_size=10.8, body_size=9.5, gap=10, dot_color=C_PURPLE)

    # Bottom Summary Comparison Strip
    draw_card(c, 36, 52, 888, 122, bg=C_BLUE_BG, border=C_BLUE)
    c.setFont(F_BOLD, 12.5)
    c.setFillColor(C_NAVY)
    c.drawString(54, 150, "多模型互補設計如何解決單一模型的結構性弱點？")
    cols = [
        ("防單一模型盲點", "兩個不同家族模型互審，單方過度樂觀或幻覺會立刻被另一方駁回。"),
        ("防 API 限流停擺", "統一限流偵測＋雙向調速梯＋雙供應商熱切換，實現 24/7 不中斷維運。"),
        ("成本與效益平衡", "主線只跑精簡唯讀稽核，高算力深度驗證僅在額度充裕（AMPLE）時啟動。"),
    ]
    for i, (h, d) in enumerate(cols):
        cx = 54 + i * 288
        c.setFillColor(C_BLUE)
        c.circle(cx + 4, 127.5, 3.2, stroke=0, fill=1)
        c.setFont(F_BOLD, 10.8)
        c.setFillColor(C_BLUE)
        c.drawString(cx + 12, 124, h)
        draw_wrapped(c, cx, 106, d, F_REG, 9.6, 268, C_SLATE, leading=14)

    c.showPage()

    # ================= SLIDE 3: PROJECT GOAL & PAIN POINTS =================
    draw_slide_chrome(c, 3, total, "內容二 · 專案目的", "目標使用者、核心痛點與純框架設計目標", "創意與實用性 · 問題導向設計")

    # Target User Banner
    draw_card(c, 36, 376, 888, 66, bg=C_EMERALD_BG, border=C_EMERALD)
    c.setFont(F_BOLD, 12.5)
    c.setFillColor(C_EMERALD)
    c.drawString(54, 419, "明確目標使用者：個人／小型團隊之 24/7 自動化系統維運開發者")
    c.setFont(F_REG, 10.3)
    c.setFillColor(C_SLATE)
    c.drawString(54, 394, "這類使用者需要全天候監控系統穩定度、持續驗證程式改進、嚴格防止未授權部署，同時必須將每日雲端 VPS 費用控制在極低預算內。")

    # 4 Pain Point -> Solution Cards (2x2 Grid)
    cards = [
        ("痛點 1：24/7 跨雲監控人力吃緊", "個人無法半夜持續監看主機磁碟、時鐘偏移、流量與服務行程異常。",
         "解法：Gemini 每小時唯讀巡檢＋每日 08:00 結論先行決策簡報，人工每天只需花 3 分鐘拍板。", C_BLUE),
        ("痛點 2：不敢讓 AI 直接修改正式環境", "單一 LLM 容易出現確認偏誤、遺漏邊界條件或誤改安全上限。",
         "解法：兩層式治理（Tier-1 強制人類拍板）＋雙 AI 交叉審查＋100% 測試／回滾防線。", C_AMBER),
        ("痛點 3：雲端高配 VPS 帳單昂貴", "編譯、離線驗證、AI 代理與正式服務同機部署，日費高達 $3.00/天（$90/月）。",
         "解法：AI 驅動三節點異質分工＋計量拒絕＋流量守門員，將日費壓降至 $0.27/天（實省 91%）。", C_EMERALD),
        ("痛點 4：單一模型 API 限流導致排程中斷", "綁死單一 LLM 供應商遇 429 限流或額度耗盡時，24/7 監控與研發流程立即停擺。",
         "解法：統一限流偵測＋雙向調速梯（2h→12h）＋Claude／Codex 零停機熱切換，維持全天候不斷線。", C_PURPLE),
    ]
    for idx, (pt, pd, sol, col) in enumerate(cards):
        row, col_i = divmod(idx, 2)
        cx = 36 + col_i * 454
        cy = 218 - row * 162
        draw_card(c, cx, cy, 434, 144, bg=C_WHITE, border=C_BORDER, accent_color=col)
        c.setFont(F_BOLD, 12)
        c.setFillColor(col)
        c.drawString(cx + 16, cy + 114, pt)
        draw_wrapped(c, cx + 16, cy + 92, pd, F_REG, 9.8, 402, C_MUTED, leading=14)
        c.setStrokeColor(HexColor("#e2e8f0"))
        c.line(cx + 16, cy + 62, cx + 418, cy + 62)
        draw_wrapped(c, cx + 16, cy + 45, sol, F_BOLD, 9.8, 402, C_NAVY, leading=14.5)

    c.showPage()

    # ================= SLIDE 4: ARCHITECTURE DIAGRAM =================
    draw_slide_chrome(c, 4, total, "系統架構總覽", "四層解耦架構：AI 治理大腦 × 三節點 FinOps × Rust 骨架", "純基礎設施邊界 · 模組化解耦")
    draw_image_fit(c, ASSETS / "fig_architecture.png", 36, 98, 888, 350, border=C_BLUE)

    # Bottom 4-Layer Strip
    layers = [
        ("L1 多 AI 大腦層", "Gemini + Claude/Codex 協作"),
        ("L2 兩層治理閘門", "Tier-1 人類拍板 / Tier-2 共識"),
        ("L3 三節點 FinOps", "日費 $3 → $0.27（省 91%）"),
        ("L4 Rust 執行骨架", "時鐘/熔斷/雜湊鏈/純 Trait"),
    ]
    for i, (lt, ld) in enumerate(layers):
        lx = 36 + i * 226
        draw_card(c, lx, 42, 212, 46, bg=C_WHITE, border=C_BORDER)
        c.setFont(F_BOLD, 10)
        c.setFillColor(C_NAVY)
        c.drawString(lx + 12, 68, lt)
        c.setFont(F_REG, 8.8)
        c.setFillColor(C_MUTED)
        c.drawString(lx + 12, 51, ld)

    c.showPage()

    # ================= SLIDE 5: PROMPTING & TWO-TIER GOVERNANCE =================
    draw_slide_chrome(c, 5, total, "內容三 · 專案重點 (1)", "Prompt 引導演進：兩層式治理與雙 AI 交叉審查", "調整與引導過程 ＋ 實測畫面")

    # Left: Prompt & Governance Iteration Process
    draw_card(c, 36, 54, 382, 390, bg=C_WHITE, border=C_BORDER, accent_color=C_AMBER)
    c.setFont(F_BOLD, 13.5)
    c.setFillColor(C_NAVY)
    c.drawString(52, 416, "Prompt 與治理規則的三階段迭代")
    draw_bullet_list(c, 52, 386, [
        ("階段 1：單一對話 → 結構化協作看板", "初期單模型容易遺忘前因並重複提出失效提案；改以共享 collab_board.md 強制記錄每輪驗證證據與簽核狀態。"),
        ("階段 2：導入交叉審查 Prompt 契約", "明確指令要求另一模型『主動檢核邊界條件、測試覆蓋率與節點資源風險』，打破單一模型確認偏誤。"),
        ("階段 3：兩層式權限切分（Two-Tier）", "Tier-1 核心正式環境與硬上限永遠升級至 08:00 人類清單；Tier-2 須 100% 測試＋0 警告＋沙盒通過＋雙 AI JOINT AGREE。"),
        ("工程門檻強制執行", "未通過靜態檢查、離線沙盒或任一方 AI 否決的變更直接 REJECT，並強制綁定原子備份與回滾計畫。"),
    ], 350, title_size=10.5, body_size=9.2, gap=10, dot_color=C_AMBER)

    # Right: Real Screenshot
    draw_image_fit(c, ASSETS / "fig_governance_screen.png", 432, 112, 492, 332, border=C_SLATE)
    draw_card(c, 432, 54, 492, 48, bg=C_AMBER_BG, border=C_AMBER)
    draw_wrapped(
        c, 444, 83,
        "截圖說明：governance_engine.py 實測 5 種邊界提案——Tier-1（PR-101）、硬上限（PR-104）與意見分歧（PR-105）皆強制升級人類；沙盒失敗（PR-103）直接 REJECT。",
        F_REG, 9.0, 468, C_NAVY, leading=13.5,
    )

    c.showPage()

    # ================= SLIDE 6: ADAPTIVE CADENCE & FAILOVER =================
    draw_slide_chrome(c, 6, total, "內容三 · 專案重點 (2)", "雙向自適應配額調速梯與跨模型零停機熱切換", "解決 429 限流中斷 ＋ 實測曲線")

    # Left: Chart
    draw_image_fit(c, ASSETS / "fig_adaptive_cadence.png", 36, 118, 534, 326, border=C_BLUE)
    draw_card(c, 36, 54, 534, 52, bg=C_BLUE_BG, border=C_BLUE)
    draw_wrapped(
        c, 48, 88,
        "圖表說明：模擬 16 個排程週期——第 3–4 輪遇 429 限流自動降速（2h→4h→6h）並關閉主動研發；第 6 輪熱切換至 Codex 續跑；連續 3 輪乾淨後自動回升至 2h AMPLE。",
        F_REG, 9.1, 510, C_NAVY, leading=13.5,
    )

    # Right: Technical Implementation Highlights
    draw_card(c, 586, 54, 338, 390, bg=C_WHITE, border=C_BORDER, accent_color=C_PURPLE)
    c.setFont(F_BOLD, 13.5)
    c.setFillColor(C_NAVY)
    c.drawString(602, 416, "四大防斷線與省額度機制")
    draw_bullet_list(c, 602, 386, [
        ("跨廠牌統一限流偵測", "partner_provider.py 以 RATE_LIMIT_RE 同時辨識 Claude 與 OpenAI 429／usage limit／credit 錯誤。"),
        ("雙向自適應調速梯", "遇限流即時沿 [2h→4h→6h→8h→12h] 升階進入 CONSERVE；連續 3 輪正常自動降階回 AMPLE。"),
        ("零停機熱切換腳本", "switch_partner_provider.sh 先跑無頭煙霧測試通過後，才以原子替換切換供應商並記錄看板。"),
        ("並發鎖與原子寫檔", "排程層加 flock 防重入，狀態檔用 tempfile + os.replace，杜絕 JSON 寫壞。"),
    ], 306, title_size=10.6, body_size=9.2, gap=11, dot_color=C_PURPLE)

    c.showPage()

    # ================= SLIDE 7: AI-DRIVEN VPS COST SAVINGS =================
    draw_slide_chrome(c, 7, total, "內容三 · 專案重點 (3)", "如何用 AI 節省 91% VPS 費用？（$3.00/天 → $0.27/天）", "日費直降為 1/11 · 年省近 $1,000")

    # Top: Dual FinOps Chart
    draw_image_fit(c, ASSETS / "fig_vps_finops.png", 36, 178, 888, 268, border=C_EMERALD)

    # Bottom: 5 Concrete AI Cost-Saving Mechanisms
    fin_cards = [
        ("1. Rust + mmap 輕量化降階", "AI 協助以純 Rust 重構並剖析 RssAnon，正式服務常駐僅 1.7G，順利降階塞進超低價 AWS ARM64 節點。"),
        ("2. 三節點異質卸載分工", "重算編譯與雙 AI 卸載至平價 Contabo；公開遙測與 VPN 移至含 1.5TB 流量的低價 Lightsail，日費僅 $0.27。"),
        ("3. AI 事前「計量拒絕」", "部署前即測出某高頻流將破 1.8TB/月、離線重播達 422.8 MiB 會 OOM，直接駁回避免超額帳單。"),
        ("4. 自動化流量與磁碟守門", "部署 vpn-quota-guard（實測僅用 6.4%）＋ Janitor／disk-cleanup.timer，EBS 穩居 43–55% 免擴容。"),
        ("5. AI 自我節流省 Token", "配額吃緊時自動退回精簡唯讀 CONSERVE 模式並善用雙訂閱備援，連同 AI API 開銷一併壓低。"),
    ]
    cw = 171
    for i, (ft, fd) in enumerate(fin_cards):
        fx = 36 + i * (cw + 8.2)
        draw_card(c, fx, 46, cw, 122, bg=C_WHITE, border=C_EMERALD, accent_color=C_EMERALD)
        c.setFont(F_BOLD, 9.2)
        c.setFillColor(C_EMERALD)
        draw_wrapped(c, fx + 9, 146, ft, F_BOLD, 9.2, cw - 18, C_EMERALD, leading=12.5)
        draw_wrapped(c, fx + 9, 118, fd, F_REG, 8.2, cw - 18, C_SLATE, leading=11.8)

    c.showPage()

    # ================= SLIDE 8: RUST SKELETON & REAL TEST SCREENSHOT =================
    draw_slide_chrome(c, 8, total, "內容三 · 專案重點 (4)", "模組化 Rust 高可靠執行骨架與自動化測試驗證", "純基礎設施骨架 · 100% PASS")

    # Left: Rust Skeleton Architecture (3 Crates)
    draw_card(c, 36, 54, 370, 390, bg=C_WHITE, border=C_BORDER, accent_color=C_EMERALD)
    c.setFont(F_BOLD, 13.5)
    c.setFillColor(C_NAVY)
    c.drawString(52, 416, "開源 Rust 執行骨架（3 個純框架 Crate）")
    draw_bullet_list(c, 52, 386, [
        ("framework-core（核心安全不變量）", "實作 ClockGuard（時鐘偏移防護）、KillSwitch（硬上限／連敗熔斷）與防竄改 FNV-1a 雜湊鏈 AuditLedger。"),
        ("framework-traits（純外掛邊界介面）", "僅定義 DecisionPlugin 與 ExecutionSink 生命週期契約，並提供 NoOp 替身，使底層骨架與上層應用完全解耦。"),
        ("framework-runtime（唯讀稽核與續跑）", "實作 IntegrityAuditor 唯讀健康探針，並驗證『快照＋尾段事件』重啟後雜湊鏈與連續執行逐位一致。"),
        ("跨平台 ARM64 友善", "零 C 相依、零非必要外部套件，支援於 Contabo 編譯驗證並穩定部署至低功耗 Graviton2 節點。"),
    ], 338, title_size=10.5, body_size=9.2, gap=10, dot_color=C_EMERALD)

    # Right: Real Terminal Test Output Screenshot
    draw_image_fit(c, ASSETS / "fig_tests_terminal.png", 420, 108, 504, 336, border=C_SLATE)
    draw_card(c, 420, 54, 504, 44, bg=C_EMERALD_BG, border=C_EMERALD)
    draw_wrapped(
        c, 432, 81,
        "真實執行截圖：Python pytest 4/4 PASSED、Rust cargo test 5/5 PASSED、cargo clippy -D warnings 0 警告，證實純框架可獨立建置與驗證。",
        F_REG, 9.0, 480, C_NAVY, leading=13,
    )

    c.showPage()

    # ================= SLIDE 9: FINAL OUTCOMES (GITHUB + COLAB) =================
    draw_slide_chrome(c, 9, total, "內容四 · 最終成果", "專案最終成果：線上即時證明 × GitHub × Google Colab", "live.101054.win · 可重現 · 免金鑰")

    # Left: Colab Demo Screenshot
    draw_image_fit(c, ASSETS / "fig_colab_demo.png", 36, 114, 540, 330, border=C_BLUE)
    draw_card(c, 36, 52, 540, 52, bg=C_BLUE_BG, border=C_BLUE)
    draw_wrapped(
        c, 48, 86,
        "多重實作展現：(1) live.101054.win 免登入即可檢視即時三節點健康心跳與遊玩《R302 雲端守門員》小遊戲；(2) Google Colab 免金鑰一鍵重現 4 大核心驗證實驗。",
        F_REG, 9.0, 516, C_NAVY, leading=13.2,
    )

    # Right: Deliverable Checklist & Real Fleet Metrics
    draw_card(c, 592, 232, 332, 212, bg=C_WHITE, border=C_BORDER, accent_color=C_BLUE)
    c.setFont(F_BOLD, 12.8)
    c.setFillColor(C_NAVY)
    c.drawString(608, 418, "完整公開實作與展示入口")
    draw_bullet_list(c, 608, 392, [
        ("live.101054.win 線上證明＋小遊戲", "免登入即時心跳（/api/public-proof）＋HTML5 互動小遊戲"),
        ("brain/ 多 AI 治理大腦", "6 個 Python 模組＋3 份去敏排程／熱切換腳本"),
        ("rust-skeleton/ 純執行骨架", "3 個可編譯 Crate＋5 項確定性安全單元測試"),
        ("notebooks/ Colab 展示", "4 大免金鑰互動實驗＋自動繪製驗證圖表"),
    ], 300, title_size=9.8, body_size=8.6, gap=6, dot_color=C_BLUE)

    draw_card(c, 592, 52, 332, 166, bg=C_NAVY, border=C_EMERALD)
    c.setFont(F_BOLD, 12.2)
    c.setFillColor(HexColor("#34d399"))
    c.drawString(608, 194, "實務長期運行驗證數據（去敏）")
    stats = [
        ("跨模型熱切換備援", "Claude / Codex 零停機"),
        ("VPS 雲端日費優化", "$3.00 → $0.27 (-91%)"),
        ("AWS 隔離節點重啟次數", "NRestarts = 0"),
        ("系統時鐘同步精度", "Chrony < 2 µs"),
        ("邊緣節點 1.5TB 流量水位", "6.42% (NORMAL)"),
    ]
    sy = 166
    for k, v in stats:
        c.setFont(F_REG, 9.5)
        c.setFillColor(C_LIGHT_TEXT)
        c.drawString(608, sy, k)
        c.setFont(F_BOLD, 10.2)
        c.setFillColor(C_WHITE)
        c.drawRightString(908, sy, v)
        sy -= 23

    c.showPage()

    # ================= SLIDE 10: NOTE 2 — AI ASSISTANCE DISCLOSURE & HUMAN UNDERSTANDING =================
    draw_slide_chrome(c, 10, total, "註二 · AI 協作聲明", "生成式 AI 協助說明、Prompt／生成截圖與個人理解闡述", "透明揭露 · 理解內化 · 非直接抄襲")

    # Left Card: Disclosure + My Own Understanding
    draw_card(c, 36, 54, 412, 390, bg=C_WHITE, border=C_PURPLE, accent_color=C_PURPLE)
    c.setFont(F_BOLD, 13.0)
    c.setFillColor(C_PURPLE)
    c.drawString(52, 418, "一、請生成式 AI 協助的部分（透明揭露）")
    y_cur = draw_wrapped(
        c, 52, 396,
        "本專案在開發過程中透過 Gemini（Antigravity CLI）與 Claude / Codex 協助：(1) Python 雙供應商切換與配額狀態機骨架、(2) Rust 安全 Trait 與單元測試樣板、(3) 雲端資源瓶頸計量與自動化清理腳本、(4) live.101054.win 免登入公開證明 API 與 Canvas 小遊戲前端。",
        F_REG, 9.1, 380, C_SLATE, leading=13.5,
    )

    c.setStrokeColor(HexColor("#e2e8f0"))
    c.line(52, y_cur - 2, 432, y_cur - 2)
    c.setFont(F_BOLD, 13.0)
    c.setFillColor(C_NAVY)
    c.drawString(52, y_cur - 22, "二、我理解後的設計邏輯與人工把關修正")
    draw_bullet_list(c, 52, y_cur - 46, [
        ("理解「原子寫檔 + flock」為何必要", "POSIX os.replace 屬檔案系統原子指標替換，可防止多守護行程同時寫 JSON 產生半截損毀；這比引入重型資料庫更契合輕量 VPS。"),
        ("親手劃定安全紅線與驗證邊界", "因為理解 LLM 有確認偏誤，我主動規定 Tier-1 與硬上限一律人類拍板，並要求 /api/public-proof 僅走白名單、/api/status 維持 401，且所有前端程式必須完全符合嚴格 CSP（零 inline script）。"),
        ("人工修正 AI 預設假設", "AI 初版曾估算雲端月費與加入過多策略敘述，我親自核對真實 AWS Cost Explorer 帳單修正為 $3.00→$0.27/天（省 91%），並逐檔審計確保公開倉庫零敏感邏輯。"),
    ], 380, title_size=9.9, body_size=8.8, gap=8, dot_color=C_PURPLE)

    # Right: Prompt + AI Generation Result Screenshot + Key Takeaway
    draw_image_fit(c, ASSETS / "fig_ai_prompt_result.png", 462, 114, 462, 330, border=C_SLATE)
    draw_card(c, 462, 54, 462, 50, bg=C_PURPLE_BG, border=C_PURPLE)
    draw_wrapped(
        c, 474, 86,
        "截圖說明：完整呈現實際下達給 AI 的結構化 Prompt 與對應生成的模組及測試結果；所有 AI 產出皆經我實際閱讀理解、跑通測試並依安全規格修改後才上線。",
        F_REG, 9.0, 438, C_NAVY, leading=13.5,
    )

    c.showPage()

    # ================= SLIDE 11: PROBLEMS ENCOUNTERED & SOLUTIONS =================
    draw_slide_chrome(c, 11, total, "反思說明 · 問題與解法", "開發過程遇到的 4 大真實問題與具體解決方案", "評分重點：專案反思說明 (30%)")

    probs = [
        (
            "問題 1：多廠商 AI CLI 限流格式不一導致排程中斷",
            "Anthropic 與 OpenAI 的限流回應（429 / usage limit / try again in）字樣不同，早期單一判斷失靈造成連續重試燒額度。",
            "實作 partner_provider.py 統一 RATE_LIMIT_RE 正則＋雙向調速梯（2h→12h）＋switch_partner_provider.sh 一鍵切換，限流時自動降為精簡唯讀。",
            C_PURPLE,
        ),
        (
            "問題 2：單一 AI 容易產生確認偏誤與未驗證變更",
            "單一模型審查自己撰寫的修補或設定檔時，容易遺漏邊界條件、靜態檢查警告或節點資源超標風險。",
            "強制導入雙模型交叉審查（Gemini × Claude/Codex）＋離線沙盒 100% 測試與 0 警告門檻，未通過或單方否決直接駁回。",
            C_RED,
        ),
        (
            "問題 3：多守護行程併發讀寫 JSON 造成狀態損毀",
            "Hourly Cron、Supervisor 與 R&D Worker 同時更新 ai_budget_policy.json 時，曾出現半寫入或排程重疊競爭。",
            "全面改用 tempfile + os.replace 原子寫檔，並於 Cron 入口加入 Linux flock 檔案鎖，徹底消除狀態競態與檔案毀損。",
            C_BLUE,
        ),
        (
            "問題 4：低價邊緣節點（909 MiB 無 Swap）OOM 與流量超標",
            "將高頻流或離線重播直接部署到 $5 Lightsail 會瞬間撐爆 909 MiB 記憶體或超過 1.5 TB 免費流量包。",
            "建立 AI『計量拒絕』稽核（事前攔截 1.85 TB/月與 422.8 MiB 任務）＋1.5 TB vpn-quota-guard＋每日 Janitor 清理排程。",
            C_EMERALD,
        ),
    ]
    for idx, (pt, root, sol, col) in enumerate(probs):
        row, col_i = divmod(idx, 2)
        cx = 36 + col_i * 454
        cy = 250 - row * 198
        draw_card(c, cx, cy, 434, 182, bg=C_WHITE, border=C_BORDER, accent_color=col)
        c.setFont(F_BOLD, 11.4)
        c.setFillColor(col)
        c.drawString(cx + 15, cy + 154, pt)
        y_next = draw_wrapped(c, cx + 15, cy + 130, f"根因：{root}", F_REG, 9.4, 404, C_MUTED, leading=13.5)
        c.setStrokeColor(HexColor("#e2e8f0"))
        c.line(cx + 15, y_next + 4, cx + 419, y_next + 4)
        draw_wrapped(c, cx + 15, y_next - 12, f"解法：{sol}", F_BOLD, 9.4, 404, C_NAVY, leading=14)

    c.showPage()

    # ================= SLIDE 12: TRADE-OFFS, LIMITATIONS & FUTURE =================
    draw_slide_chrome(c, 12, total, "反思說明 · 取捨與展望", "設計取捨、目前限制與未來改進方向", "評分重點：批判性思考與架構演進")

    # 3 Vertical Columns
    cols_data = [
        (
            "設計取捨（Trade-offs）",
            C_BLUE,
            C_BLUE_BG,
            [
                ("安全優先於全自動速度", "刻意犧牲『AI 即時自動上線 Tier-1』的便利，換取零未授權正式環境異動與可追溯的人類簽核。"),
                ("雙模型 Token 成本 vs 審查品質", "雙 AI 互審雖多耗一倍驗證 Token，但透過 CONSERVE 節流與事前攔截異常變更，整體維護成本顯著降低。"),
                ("異質多節點省費 vs 維運複雜度", "拆分三台異質主機雖增加跨節點同步成本，但搭配自動化唯讀稽核與清理排程，換得日費狂省 91% 的長期優勢。"),
            ],
        ),
        (
            "目前系統限制（Limitations）",
            C_AMBER,
            C_AMBER_BG,
            [
                ("硬安全上限仍仰賴人工校準", "系統可保護硬上限不被 AI 突破，但上限本身仍須由人類依系統規模與負載變化定期檢視。"),
                ("多雲節點拓撲為靜態配置", "三節點分工規則目前定義於靜態設定檔，尚無法依即時雲端價格自動動態開關機。"),
                ("治理操作偏重終端與文字檔", "協作看板與 08:00 決策清單以 Markdown 呈現，對非工程師使用者的操作門檻仍偏高。"),
            ],
        ),
        (
            "未來改進方向（Roadmap）",
            C_EMERALD,
            C_EMERALD_BG,
            [
                ("自動化混沌演練（Chaos Testing）", "定期在離線沙盒注入模擬斷線、429 風暴與時鐘漂移，持續驗證熔斷與切換回復時間。"),
                ("彈性 Spot／按需運算排程", "結合雲端 API，僅在執行重型編譯或驗證時動態啟動臨時節點，結束立即釋放再降 30% 費用。"),
                ("Web 互動治理與簽核儀表板", "將 08:00 決策選單與雙 AI 辯論紀錄整合為行動端單鍵核准介面，並串接即時費用告警。"),
            ],
        ),
    ]
    for i, (heading, col, bg, items) in enumerate(cols_data):
        cx = 36 + i * 302
        draw_card(c, cx, 52, 284, 392, bg=C_WHITE, border=col, accent_color=col)
        c.setFillColor(bg)
        c.roundRect(cx + 12, 396, 260, 32, 6, stroke=0, fill=1)
        c.setFont(F_BOLD, 12.2)
        c.setFillColor(col)
        c.drawCentredString(cx + 142, 407, heading)
        draw_bullet_list(c, cx + 14, 372, items, 256, title_size=10.3, body_size=9.1, gap=14, dot_color=col)

    c.showPage()

    # ================= SLIDE 13: SUMMARY & RUBRIC CHECKLIST =================
    draw_slide_chrome(c, 13, total, "總結與資源", "總結：以多 AI 治理與 FinOps 打造安全且省錢的自動化骨架", "Thank You · Q&A")

    # Summary Highlight Box
    draw_card(c, 36, 336, 888, 104, bg=C_NAVY, border=C_BLUE)
    c.setFont(F_BOLD, 15.5)
    c.setFillColor(C_WHITE)
    c.drawString(56, 408, "核心結論：生成式 AI 不只用來寫程式，更能成為 24/7 系統的『治理防線』與『雲端省錢大腦』")
    draw_wrapped(
        c, 56, 382,
        "透過 Gemini＋Claude/Codex 雙模型交叉審查、兩層式人類把關、自適應配額熱切換、三節點 AI FinOps（日費 $3.00 → $0.27 省 91%）以及模組化 Rust 執行骨架，成功兼顧系統安全、維運效率、極低雲端成本與開源可重現性。",
        F_REG, 10.6, 848, C_LIGHT_TEXT, leading=16,
    )

    # Self-check alignment with grading rubric
    draw_card(c, 36, 174, 888, 146, bg=C_WHITE, border=C_BORDER, accent_color=C_EMERALD)
    c.setFont(F_BOLD, 12.5)
    c.setFillColor(C_NAVY)
    c.drawString(54, 294, "作業繳交項目與評分標準完整對應")
    checks = [
        ("專案完整度 (35%)", "live.101054.win 線上證明＋GitHub 純框架＋Python/Rust 100% PASS＋Colab 4 實驗重現。"),
        ("創意與實用性 (35%)", "雙 AI 交叉審查＋跨供應商無縫切換＋AI 驅動 FinOps 日費 $3.00→$0.27（省 91%）＋互動小遊戲。"),
        ("反思與 AI 揭露 (30%)", "含註二 Prompt／生成截圖與理解說明、4 大難題取捨，並附 3 分鐘內 YouTube 實機 Demo。"),
    ]
    cy = 266
    for ch_t, ch_d in checks:
        c.setFillColor(C_EMERALD)
        c.roundRect(54, cy - 2, 34, 15, 7, stroke=0, fill=1)
        c.setFont(F_BOLD, 8.2)
        c.setFillColor(C_WHITE)
        c.drawCentredString(71, cy + 2.5, "OK")
        c.setFont(F_BOLD, 10.6)
        c.setFillColor(C_EMERALD)
        c.drawString(96, cy, ch_t)
        c.setFont(F_REG, 9.8)
        c.setFillColor(C_SLATE)
        c.drawString(245, cy, ch_d)
        cy -= 28

    # 4 Resource Links Repeat
    card_w = 213
    gap = 12
    draw_link_card(c, 36, 52, card_w, 102, "3 分鐘介紹影片", "YouTube Demo 連結", youtube_url, C_RED)
    draw_link_card(c, 36 + (card_w + gap), 52, card_w, 102, "免登入證明＆小遊戲", "線上實作展示網站", live_url, C_AMBER)
    draw_link_card(c, 36 + (card_w + gap) * 2, 52, card_w, 102, "純框架原始碼", "GitHub Repository", github_url, C_BLUE)
    draw_link_card(c, 36 + (card_w + gap) * 3, 52, card_w, 102, "免金鑰互動體驗", "Google Colab Notebook", colab_url, C_EMERALD)

    c.showPage()
    c.save()
    print(f"Successfully generated {total}-slide PDF: {out_pdf} ({out_pdf.stat().st_size // 1024} KB)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build R302 Multi-AI Framework Presentation PDF")
    parser.add_argument(
        "--youtube",
        default="https://youtu.be/z2pR6XYlD98",
        help="YouTube 3-minute demo video URL placed on slide 1 & last slide",
    )
    parser.add_argument(
        "--github",
        default="https://github.com/101054qq/r302-multi-ai-framework",
        help="GitHub repository URL",
    )
    parser.add_argument(
        "--colab",
        default="",
        help="Google Colab URL (auto-derived from --github if omitted)",
    )
    parser.add_argument(
        "--live",
        default="https://live.101054.win/",
        help="Live public proof & mini-game URL",
    )
    parser.add_argument("--out", default=str(OUT_PDF), help="Output PDF path")
    args = parser.parse_args()

    colab_url = args.colab
    if not colab_url:
        gh_clean = args.github.rstrip("/").replace("https://github.com/", "")
        colab_url = f"https://colab.research.google.com/github/{gh_clean}/blob/main/notebooks/R302_Multi_AI_Framework_Demo.ipynb"

    build_pdf(args.youtube, args.github, colab_url, args.live, Path(args.out))


if __name__ == "__main__":
    main()
