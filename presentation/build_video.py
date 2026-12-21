#!/usr/bin/env python3
"""Build a 1080p YouTube-ready (<3 min) Demo MP4 video combining:
  - Rendered 16:9 PDF slides
  - User-supplied screenshots (framed cleanly onto 1920x1080 canvas)
  - Natural Taiwan Mandarin neural TTS narration (edge-tts)
  - Burned-in Traditional Chinese subtitles + smooth H.264/AAC encoding

Usage:
  python3 build_video.py --voice zh-TW-YunJheNeural --out R302_Demo_Video_3min.mp4
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import List, Tuple

import imageio_ffmpeg
import pypdfium2 as pdfium
from gtts import gTTS
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PDF_PATH = HERE / "R302_Multi_AI_Framework_Presentation.pdf"
USER_SHOTS_DIR = HERE / "user_screenshots"
FONT_DIR = Path(
    os.environ.get(
        "R302_FONT_DIR",
        "/home/ubuntu/.gemini/antigravity-cli/brain/b86c7d83-82e3-43cc-a26d-be67f1735e13/scratch/fonts",
    )
)
FONT_BOLD = FONT_DIR / "NotoSansTC-Static-Bold.ttf"
FONT_REG = FONT_DIR / "NotoSansTC-Static-Regular.ttf"

W, H = 1920, 1080
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def render_pdf_slides(pdf_path: Path, out_dir: Path) -> List[Path]:
    """Render every page of the PDF to crisp 1920x1080 PNG."""
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = pdfium.PdfDocument(str(pdf_path))
    paths: List[Path] = []
    for i in range(len(doc)):
        page = doc[i]
        # 960pt x 540pt -> scale=2.0 gives exact 1920x1080
        pil_img = page.render(scale=2.0).to_pil().convert("RGB").resize((W, H), Image.LANCZOS)
        p = out_dir / f"slide_{i + 1:02d}.png"
        pil_img.save(p, "PNG")
        paths.append(p)
    return paths


def frame_screenshot(img_path: Path, caption: str, out_path: Path) -> Path:
    """Place any user screenshot nicely centered onto a sleek 1920x1080 dark canvas."""
    canvas = Image.new("RGB", (W, H), "#0f172a")
    draw = ImageDraw.Draw(canvas)

    # Top bar
    draw.rectangle([(0, 0), (W, 74)], fill="#1e293b")
    draw.rectangle([(0, 74), (W, 78)], fill="#2563eb")
    f_head = ImageFont.truetype(str(FONT_BOLD if FONT_BOLD.is_file() else FONT_REG), 30)
    draw.text((48, 20), caption, font=f_head, fill="#f8fafc")

    # Fit screenshot inside safe area (leave bottom 110px for subtitle bar)
    max_w, max_h = W - 120, H - 78 - 130 - 36
    with Image.open(img_path) as raw:
        im = raw.convert("RGB")
        scale = min(max_w / im.width, max_h / im.height)
        nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
        im_resized = im.resize((nw, nh), Image.LANCZOS)

    x0 = (W - nw) // 2
    y0 = 78 + 20 + (max_h - nh) // 2
    # Subtle frame border
    draw.rounded_rectangle([(x0 - 6, y0 - 6), (x0 + nw + 6, y0 + nh + 6)], radius=12, fill="#334155")
    canvas.paste(im_resized, (x0, y0))
    canvas.save(out_path, "PNG")
    return out_path


def burn_subtitle(img_path: Path, subtitle: str, out_path: Path) -> Path:
    """Burn clean, readable Traditional Chinese subtitle pill at the bottom of a 1920x1080 frame."""
    im = Image.open(img_path).convert("RGBA")
    overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font = ImageFont.truetype(str(FONT_BOLD if FONT_BOLD.is_file() else FONT_REG), 30)

    # Simple 2-line wrap if needed (max ~46 CJK chars per line)
    max_px = W - 200
    lines: List[str] = []
    cur = ""
    for ch in subtitle.strip():
        cand = cur + ch
        if draw.textlength(cand, font=font) <= max_px:
            cur = cand
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    lines = lines[:2]

    line_h = 40
    box_h = 24 + len(lines) * line_h
    y_top = H - box_h - 18
    max_line_w = max(draw.textlength(ln, font=font) for ln in lines)
    box_w = min(W - 80, int(max_line_w) + 64)
    x_left = (W - box_w) // 2

    draw.rounded_rectangle(
        [(x_left, y_top), (x_left + box_w, y_top + box_h)],
        radius=14,
        fill=(15, 23, 42, 215),
        outline=(59, 130, 246, 180),
        width=2,
    )
    ty = y_top + 12
    for ln in lines:
        lw = draw.textlength(ln, font=font)
        draw.text(((W - lw) / 2, ty), ln, font=font, fill=(248, 250, 252, 255))
        ty += line_h

    composed = Image.alpha_composite(im, overlay).convert("RGB")
    composed.save(out_path, "PNG")
    return out_path


def probe_duration(media_path: Path) -> float:
    """Measure audio duration in seconds via ffmpeg stderr parsing."""
    res = subprocess.run([FFMPEG, "-i", str(media_path)], capture_output=True, text=True)
    for line in res.stderr.splitlines():
        if "Duration:" in line:
            part = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = part.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 4.0


def synthesize_clip(text: str, tempo: float, out_mp3: Path, tmp_dir: Path) -> float:
    raw_mp3 = tmp_dir / f"raw_{out_mp3.name}"
    gTTS(text=text, lang="zh-TW").save(str(raw_mp3))
    if abs(tempo - 1.0) > 0.01:
        subprocess.run(
            [
                FFMPEG, "-y", "-i", str(raw_mp3),
                "-filter:a", f"atempo={tempo:.3f}",
                "-c:a", "libmp3lame", "-b:a", "192k",
                str(out_mp3),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    else:
        raw_mp3.replace(out_mp3)
    return probe_duration(out_mp3)


def default_storyboard(slides: List[Path], user_shots: List[Tuple[Path, str, str]], work_dir: Path) -> List[Tuple[Path, str, str]]:
    """Return list of (image_path, spoken_text, subtitle_text)."""
    scenes: List[Tuple[Path, str, str]] = [
        (
            slides[0],
            "大家好！今天介紹我的專題：R302 多 AI 協作自治治理與雲端省費框架，結合多模型協作、三節點 VPS 省費架構與高可靠 Rust 執行骨架。",
            "R302 多 AI 協作自治治理與雲端省費框架（總長 3 分鐘內）",
        ),
        (
            slides[2],
            "個人維運二十四小時自動化系統時，常面臨四大痛點：跨雲監控吃緊、不敢授權單一 AI 改正式環境、高配 VPS 帳單昂貴，以及單一模型限流停擺。",
            "四大核心痛點：監控人力、安全授權、VPS 費用與 API 限流中斷",
        ),
        (
            slides[1],
            "在模型設計上，我採用雙 AI 協作架構：由 Google Gemini 擔任每小時唯讀稽核與每日八點決策簡報官；搭配 Claude Code 與 OpenAI Codex 雙備援工程師，彼此交叉審查。",
            "多模型分工：Google Gemini（總稽核）× Claude / Codex（雙備援工程師）",
        ),
        (
            slides[3],
            "整體採四層解耦與三節點異質架構：研發與雙 AI 跑在平價大記憶體 Contabo；正式服務獨立隔離在低價 AWS ARM64；邊緣公開遙測與 VPN 交給含一點五 TB 流量的 Lightsail。",
            "四層解耦 × 三節點異質分工：Contabo 研發、AWS ARM64 隔離、Lightsail 邊緣",
        ),
        (
            slides[4],
            "治理上透過三階段 Prompt 迭代建立兩層權限：核心 Tier 1 與硬安全上限一律由人類拍板；Tier 2 則須通過百分之百測試、零警告、沙盒驗證與雙 AI 共同簽核才放行。",
            "兩層式權限治理：Tier-1 強制人類拍板，Tier-2 須工程門檻全過＋雙 AI 共識",
        ),
        (
            slides[5],
            "遇到四二九限流時，系統透過統一正則自動沿兩小時到十二小時調速梯降速進入精簡模式，並可一鍵熱切換備援模型，連續三次正常後自動回復全速。",
            "自適應配額調速梯（2h→12h）＋跨廠商零停機熱切換",
        ),
        (
            slides[6],
            "最關鍵的雲端省費成果：透過 AI 協助以純 Rust 輕量化、三節點卸載、事前計量拒絕高流量與高記憶體風險任務，加上流量守門員與磁碟清理，把日費從每天三美元壓降到零點二七美元，實省百分之九十一！",
            "AI 驅動 FinOps：VPS 日費從 $3.00 壓降至 $0.27（實省 91%！）",
        ),
        (
            slides[7],
            "開源的 Rust 執行骨架包含時鐘防護、硬上限熔斷、防竄改雜湊鏈帳本與純外掛介面，Python 與 Rust 自動化測試及靜態檢查全部一次通過零警告。",
            "模組化 Rust 執行骨架：pytest 4/4、cargo test 5/5、clippy 0 警告",
        ),
        (
            slides[8],
            "我們也在 GitHub 附上免金鑰 Google Colab 互動展示，評審打開就能一鍵重現配額調速曲線、兩層治理閘門、省費模擬與雜湊鏈快照續跑驗證。",
            "開源 GitHub 倉庫 ＋ 免金鑰 Google Colab 一鍵互動驗證",
        ),
    ]

    # Splice user-provided screenshots cleanly right into the Demo showcase!
    for idx, (shot_path, cap, spoken) in enumerate(user_shots, 1):
        framed = frame_screenshot(shot_path, cap, work_dir / f"user_shot_{idx:02d}.png")
        scenes.append((framed, spoken, cap))

    scenes.extend([
        (
            slides[9],
            "開發中我們解決了跨廠牌限流格式不一、單一 AI 確認偏誤、多行程寫檔競態與小節點記憶體爆表四大難題，並強化原子寫檔與排程互斥鎖。",
            "開發實戰反思：4 大真實問題根因與具體工程解法",
        ),
        (
            slides[10],
            "設計取捨上我以安全優先於全自動速度，換取零未授權正式環境異動；未來規劃導入自動化混沌演練、按需彈性節點與行動端簽核介面。",
            "設計取捨、目前限制與未來改進藍圖",
        ),
        (
            slides[11],
            "總結來說，生成式 AI 不只用來寫程式，更能成為系統的安全治理防線與雲端省錢大腦。GitHub 與 Colab 連結都在簡報首頁，謝謝大家！",
            "感謝觀看！GitHub 與 Colab 連結皆附於簡報首頁與末頁",
        ),
    ])
    return scenes


def build_video(
    tempo: float,
    out_mp4: Path,
    manifest_json: Path | None = None,
) -> None:
    with tempfile.TemporaryDirectory(prefix="r302_video_") as tmp:
        work = Path(tmp)
        slides = render_pdf_slides(PDF_PATH, work / "slides")

        user_shots: List[Tuple[Path, str, str]] = []
        if manifest_json and manifest_json.is_file():
            items = json.loads(manifest_json.read_text(encoding="utf-8"))
            for item in items:
                p = Path(item["path"])
                if p.is_file():
                    user_shots.append((p, item.get("caption", "實機操作截圖展示"), item.get("narration", "這是系統實際運行的操作畫面。")))
        elif USER_SHOTS_DIR.is_dir():
            for idx, p in enumerate(sorted(USER_SHOTS_DIR.glob("*")), 1):
                if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
                    user_shots.append((p, f"實機展示畫面 ({idx})", f"接下來看到的是實際操作畫面展示之{idx}，完整呈現框架在實務環境中的運作狀態。"))

        scenes = default_storyboard(slides, user_shots, work)

        # Synthesize audio & build per-scene MP4 segments
        seg_files: List[Path] = []
        total_sec = 0.0
        for idx, (img_p, spoken, sub) in enumerate(scenes, 1):
            mp3_p = work / f"audio_{idx:02d}.mp3"
            dur = synthesize_clip(spoken, tempo, mp3_p, work)
            pad_dur = dur + 0.45
            total_sec += pad_dur

            sub_img = burn_subtitle(img_p, sub, work / f"frame_{idx:02d}.png")
            seg_mp4 = work / f"seg_{idx:02d}.mp4"
            cmd = [
                FFMPEG, "-y",
                "-loop", "1", "-t", f"{pad_dur:.3f}", "-i", str(sub_img),
                "-i", str(mp3_p),
                "-vf", f"scale={W}:{H},fps=30,fade=t=in:st=0:d=0.25,fade=t=out:st={max(0.0, pad_dur - 0.25):.3f}:d=0.25",
                "-af", "apad=pad_dur=0.45",
                "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                "-shortest",
                str(seg_mp4),
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            seg_files.append(seg_mp4)
            print(f"  Scene {idx:02d}: {pad_dur:5.2f}s | {sub}")

        # Concatenate all segments
        concat_txt = work / "concat.txt"
        concat_txt.write_text("".join(f"file '{p}'\n" for p in seg_files), encoding="utf-8")
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                "-movflags", "+faststart",
                str(out_mp4),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        final_dur = probe_duration(out_mp4)
        print(f"\nDONE! Generated YouTube-ready 1080p MP4: {out_mp4}")
        print(f"Total duration: {final_dur:.1f}s ({int(final_dur // 60)}m {int(final_dur % 60):02d}s) | Size: {out_mp4.stat().st_size / (1024 * 1024):.2f} MB")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build <3-minute 1080p Demo MP4 video")
    parser.add_argument("--tempo", type=float, default=1.18, help="Narration speed multiplier (default 1.18x)")
    parser.add_argument("--manifest", default="", help="Optional JSON manifest for user screenshots")
    parser.add_argument("--out", default=str(HERE / "R302_Demo_Video_3min.mp4"), help="Output MP4 path")
    args = parser.parse_args()
    build_video(args.tempo, Path(args.out), Path(args.manifest) if args.manifest else None)


if __name__ == "__main__":
    main()
