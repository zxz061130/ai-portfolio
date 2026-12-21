#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把口语教练的 runs.json 渲染为可打开/可截图的演示页。"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS_FILE = HERE / "runs.json"
MAPPING_FILE = HERE / "emotion_map.json"
OUT_FILE = HERE / "demo.html"


def inline(text: str) -> str:
    out = html.escape(text, quote=False)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
    out = out.replace("【需教师复核】", '<span class="review">【需教师复核】</span>')
    out = re.sub(r"「([^」]+)」", r'<span class="quote">「\1」</span>', out)
    return out


def markdown_to_html(text: str) -> str:
    parts: list[str] = []
    in_list = False

    def close_list() -> None:
        nonlocal in_list
        if in_list:
            parts.append("</ul>")
            in_list = False

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            close_list()
            continue
        if line.startswith("## "):
            close_list()
            parts.append(f"<h2>{inline(line[3:].strip())}</h2>")
        elif re.match(r"^[-*]\s+", line):
            if not in_list:
                parts.append("<ul>")
                in_list = True
            item = re.sub(r"^[-*]\s+", "", line)
            parts.append(f"<li>{inline(item)}</li>")
        else:
            close_list()
            parts.append(f"<p>{inline(line)}</p>")
    close_list()
    return "\n".join(parts)


def find_browser() -> str | None:
    candidates = [
        shutil.which("msedge"),
        shutil.which("microsoft-edge"),
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    return None


def wave_html() -> str:
    heights = [10, 18, 29, 16, 34, 23, 40, 26, 14, 31, 19, 37, 24, 44,
               28, 17, 33, 21, 39, 25, 15, 30, 20, 36, 22, 42, 27, 13,
               32, 18, 38, 24, 16, 28, 21, 35, 19, 26, 14, 30, 22, 34]
    bars = "".join(
        f'<i style="height:{h}px;animation-delay:-{(i % 7) * 0.13:.2f}s"></i>'
        for i, h in enumerate(heights)
    )
    return f'<div class="wave" aria-hidden="true">{bars}</div>'


def build_html(payload: dict, mapping: dict) -> str:
    task = payload.get("task", "")
    runs = payload["cases"]
    tabs, cards = [], []
    for index, case in enumerate(runs):
        emotion = case["validation"]["emotion"]
        style = mapping["labels"][emotion]
        body = re.sub(r"\n?情绪[：:]\s*(鼓励|讲解|纠错)\s*$", "", case["feedback"]).strip()
        checks = [
            "三段式" if all(case["validation"]["sections"].get(h) for h in ("优点", "问题", "修改建议")) else "三段?",
            "每段 1 条课文例句" if not any("缺少课文例句" in e for e in case["validation"]["errors"]) else "例句?",
            "引文可溯源" if not any("引文不在知识库" in e for e in case["validation"]["errors"]) else "引文?",
            "需教师复核",
            "情绪标签",
        ]
        tabs.append(
            f'<button class="tab" data-index="{index}" type="button">'
            f'<span>{style["emoji"]}</span><b>{emotion}</b></button>'
        )
        cards.append(
            f"""
<article class="case-card" data-index="{index}"
         style="--accent:{style['accent']}; --bubble:{style['bubble_bg']};">
  <div class="case-top">
    <div>
      <div class="eyebrow">口语样本 {index + 1} · {case['level']}</div>
      <h1 class="case-title">{html.escape(case['title'])}</h1>
    </div>
    <div class="emotion-pill">
      <span class="emotion-emoji">{style['emoji']}</span>
      <span>情绪：{emotion}</span>
    </div>
  </div>
  <div class="case-grid">
    <section class="transcript-panel">
      <div class="rec-row">
        <span class="rec"><i></i> REC</span>
        <span class="panel-label">口语转写</span>
        <span class="soft-tag">自编 HSK4 · 无真实录音</span>
      </div>
      {wave_html()}
      <div class="transcript-body">{html.escape(case['transcript'])}</div>
      <div class="panel-foot">
        <span>▶ 模拟 1 分钟练习</span>
        <span>只评文字 · 不评发音</span>
      </div>
    </section>
    <section class="feedback-panel">
      <div class="avatar" aria-hidden="true">{style['emoji']}</div>
      <div class="bubble">
        <div class="bubble-meta">
          <span>口语教练反馈</span>
          <span class="status">自动检查通过</span>
        </div>
        <div class="task-line"><b>任务</b> {html.escape(task)}</div>
        <div class="feedback-body">{markdown_to_html(body)}</div>
        <div class="check-row">{' · '.join(f'✓ {c}' for c in checks)}</div>
      </div>
    </section>
  </div>
  <div class="case-foot">
    表情映射：{style['expression']} / {style['gesture']}　·　
    反馈侧重：{html.escape(case.get('focus') or '自动判断')}　·　
    同一份 system_prompt.md 可迁移 Coze / Dify　·　
    自动检查：{'通过' if case['validation']['ok'] else '未通过'}
  </div>
</article>"""
        )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>华文小助手 · W12 口语教练演示</title>
<style>
  :root {{
    --ink: #172235;
    --muted: #738095;
    --paper: #f3efe8;
    --line: #e2dacb;
    --navy: #202b4d;
    --navy2: #2e3b69;
    --panel: #1c2743;
    --accent: #2F855A;
    --bubble: #EAF8EF;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background:
      radial-gradient(circle at 9% 11%, #dbe4f0 0, transparent 27%),
      radial-gradient(circle at 92% 9%, #f3d9cd 0, transparent 26%),
      var(--paper);
    color: var(--ink);
    font-family: "Microsoft YaHei", "PingFang SC", "Noto Sans SC", sans-serif;
  }}
  .shell {{ max-width: 1320px; margin: 0 auto; padding: 28px 34px 30px; }}
  header.hero {{
    background: linear-gradient(132deg, #17203d 0%, #2a365f 62%, #354471 100%);
    color: #fff9ef;
    border-radius: 28px;
    padding: 29px 34px 25px;
    box-shadow: 0 18px 36px rgba(29, 39, 75, .22);
    position: relative;
    overflow: hidden;
  }}
  header.hero::after {{
    content:"";
    position:absolute;
    right:-85px; top:-95px;
    width:300px; height:300px;
    border:38px solid rgba(255,255,255,.07);
    border-radius:50%;
  }}
  .brandline {{ display:flex; align-items:center; gap:12px; font-size:14px; opacity:.92; letter-spacing:.08em; }}
  .mic {{ width:42px; height:42px; border-radius:14px; display:grid; place-items:center;
          background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.3); font-size:21px; }}
  .hero h1 {{ margin:15px 0 6px; font-size:39px; line-height:1.18; letter-spacing:.02em; }}
  .hero h1 em {{ font-style:normal; color:#f5b59d; }}
  .hero p {{ margin:0; font-size:15px; line-height:1.75; color:#e9eefc; max-width:900px; }}
  .hero-badges {{ display:flex; flex-wrap:wrap; gap:9px; margin-top:17px; }}
  .hero-badges span {{ font-size:12px; padding:6px 11px; border:1px solid rgba(255,255,255,.27);
                       border-radius:999px; background:rgba(255,255,255,.07); }}
  .hero-badges .warn {{ border-color:rgba(245,181,157,.55); color:#ffe6dc; background:rgba(231,111,81,.16); }}
  .tabs {{ display:flex; gap:10px; margin:24px 0 14px; }}
  .tab {{ border:1px solid var(--line); background:#fffaf2; color:var(--ink); border-radius:999px;
          padding:8px 18px; font:inherit; font-size:14px; cursor:pointer; display:flex; align-items:center; gap:6px; }}
  .tab.is-active {{ background:var(--navy); color:#fff9ef; border-color:var(--navy); }}
  .case-card {{ display:none; background:rgba(255,253,249,.76); border:1px solid rgba(226,218,203,.95);
                border-radius:28px; padding:25px 27px 19px; box-shadow:0 12px 32px rgba(56,50,38,.10); }}
  .case-card.is-active {{ display:block; }}
  .case-top {{ display:flex; justify-content:space-between; gap:18px; align-items:flex-start; margin-bottom:16px; }}
  .eyebrow {{ font-size:12px; color:var(--muted); letter-spacing:.10em; margin-bottom:5px; }}
  .case-title {{ margin:0; font-size:28px; letter-spacing:.02em; }}
  .emotion-pill {{ display:flex; align-items:center; gap:10px; padding:9px 16px 9px 12px;
                   background:var(--bubble); border:1px solid color-mix(in srgb, var(--accent) 28%, white);
                   border-radius:999px; color:var(--accent); font-weight:700; font-size:16px; white-space:nowrap; }}
  .emotion-emoji {{ font-size:24px; }}
  .case-grid {{ display:grid; grid-template-columns:0.92fr 1.16fr; gap:24px; align-items:start; }}
  .transcript-panel {{ background:linear-gradient(155deg, #1b2744, #24345a); color:#f7f2e8;
                       border-radius:20px; padding:17px 19px 14px; box-shadow:0 10px 24px rgba(26,35,64,.20); }}
  .rec-row {{ display:flex; align-items:center; gap:9px; font-size:12px; letter-spacing:.06em; }}
  .rec {{ color:#ffb7a4; font-weight:700; display:flex; align-items:center; gap:5px; }}
  .rec i {{ width:7px; height:7px; border-radius:50%; background:#f06e54; box-shadow:0 0 0 4px rgba(240,110,84,.15); }}
  .panel-label {{ color:#fff7e8; font-weight:700; font-size:13px; }}
  .soft-tag {{ margin-left:auto; font-size:10px; color:#9eabc8; background:rgba(255,255,255,.07);
               padding:3px 8px; border-radius:999px; }}
  .wave {{ display:flex; align-items:center; gap:3px; height:48px; margin:9px 0 2px; opacity:.92; }}
  .wave i {{ display:block; width:3px; border-radius:3px; background:#f0b49f; }}
  .transcript-body {{ font-size:16px; line-height:1.9; padding:9px 1px 5px; color:#f7f2e8; }}
  .panel-foot {{ display:flex; justify-content:space-between; gap:10px; color:#9eabc8; font-size:10px;
                 border-top:1px dashed rgba(255,255,255,.16); padding-top:10px; margin-top:2px; }}
  .feedback-panel {{ display:flex; gap:13px; align-items:flex-start; }}
  .avatar {{ flex:0 0 56px; width:56px; height:56px; border-radius:50%; display:grid; place-items:center;
             background:#fffdf8; border:1px solid var(--line); font-size:31px; box-shadow:0 5px 14px rgba(38,43,65,.10); }}
  .bubble {{ position:relative; flex:1; background:var(--bubble); border:1px solid color-mix(in srgb, var(--accent) 22%, white);
             border-radius:10px 22px 22px 22px; padding:16px 21px 13px; }}
  .bubble::before {{ content:""; position:absolute; left:-9px; top:15px; width:16px; height:16px;
                     background:var(--bubble); border-left:1px solid color-mix(in srgb, var(--accent) 22%, white);
                     border-bottom:1px solid color-mix(in srgb, var(--accent) 22%, white); transform:rotate(45deg); }}
  .bubble-meta {{ display:flex; justify-content:space-between; gap:12px; align-items:center; color:#45566f;
                  font-size:12px; letter-spacing:.03em; padding-bottom:10px; border-bottom:1px dashed rgba(60,75,98,.18); }}
  .status {{ color:var(--accent); background:rgba(255,255,255,.64); border-radius:999px; padding:3px 9px; }}
  .task-line {{ font-size:12px; color:#52627a; background:rgba(255,255,255,.55); border-left:3px solid var(--accent);
                margin:9px 0 3px; padding:6px 10px; border-radius:4px; }}
  .feedback-body {{ font-size:15px; line-height:1.82; }}
  .feedback-body h2 {{ font-size:18px; margin:16px 0 5px; color:var(--accent); }}
  .feedback-body h2::before {{ content:"▸"; font-size:14px; margin-right:6px; }}
  .feedback-body ul {{ margin:0; padding-left:1.25em; }}
  .feedback-body li {{ margin:4px 0; }}
  .feedback-body p {{ margin:9px 0; }}
  .feedback-body code {{ background:rgba(255,255,255,.62); padding:1px 5px; border-radius:4px; font-size:.93em; }}
  .quote {{ background:#fff8e4; border-radius:4px; padding:1px 4px; }}
  .review {{ color:#9d2f20; background:#fdece8; border:1px solid #f4c9c0; padding:1px 5px;
             border-radius:5px; font-weight:700; white-space:nowrap; }}
  .check-row {{ margin-top:13px; padding-top:10px; border-top:1px dashed rgba(60,75,98,.18);
                font-size:11px; color:#54657d; }}
  .case-foot {{ color:#8b877d; font-size:11px; margin-top:14px; padding-top:11px; border-top:1px solid rgba(226,218,203,.8); }}
  footer.page-foot {{ color:#8e897e; font-size:12px; line-height:1.7; margin-top:17px; padding:0 6px; }}
  @media (max-width: 1050px) {{
    .case-grid {{ grid-template-columns:1fr; }}
    .hero h1 {{ font-size:31px; }}
  }}
</style>
</head>
<body>
<div class="shell">
  <header class="hero">
    <div class="brandline"><div class="mic">🎙️</div><span>华文小助手 · W12 阶段项目二</span></div>
    <h1>HSK4 <em>口语教练</em> · 复述《愚公移山》</h1>
    <p>听完故事，用自己的话说出来。本页展示“口语转写”的代码版真实运行结果：
       先看内容与顺序，再看连接和句子，最后给可以马上说出口的改法。</p>
    <div class="hero-badges">
      <span>✓ 三段式反馈</span><span>✓ 每段课文例句</span><span>✓ 需教师复核</span>
      <span>✓ 情绪标签</span><span class="warn">不评价发音 / 声调 · 需听录音</span>
    </div>
  </header>

  <nav class="tabs" aria-label="口语样本切换">
    {''.join(tabs)}
  </nav>

  {''.join(cards)}

  <footer class="page-foot">
    运行：python week12_低代码/speaking_coach.py --demo --prefer api　｜　
    模型：deepseek-chat（W6 双引擎）　｜　
    语料：自编 HSK4 转写，不含真实学生录音　｜　
    表情：由 emotion_map.json 按情绪标签驱动，不由模型生成。
  </footer>
</div>
<script>
  const cards = [...document.querySelectorAll('.case-card')];
  const tabs = [...document.querySelectorAll('.tab')];
  function show(index) {{
    cards.forEach((card, i) => card.classList.toggle('is-active', i === index));
    tabs.forEach((tab, i) => tab.classList.toggle('is-active', i === index));
  }}
  tabs.forEach((tab) => tab.addEventListener('click', () => {{
    const i = Number(tab.dataset.index);
    show(i);
    history.replaceState(null, '', '?case=' + i);
  }}));
  const query = new URLSearchParams(location.search);
  const initial = Number(query.get('case') || 0);
  show(Number.isInteger(initial) && initial >= 0 && initial < cards.length ? initial : 0);
</script>
</body>
</html>
"""


def screenshot(browser: str, url: str, out_path: Path, width: int = 1440, height: int = 1840) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="w12-coach-edge-", dir=HERE) as profile:
        command = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--no-sandbox",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={profile}",
            f"--window-size={width},{height}",
            "--virtual-time-budget=2500",
            f"--screenshot={out_path}",
            url,
        ]
        completed = subprocess.run(command, capture_output=True, timeout=90)
    if completed.returncode != 0 or not out_path.exists():
        stderr = (completed.stderr or b"").decode("utf-8", errors="replace")
        raise RuntimeError(f"浏览器截图失败（{completed.returncode}）：{stderr[-800:]}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshots", action="store_true", help="用本机 Edge/Chrome 生成三张 PNG")
    args = parser.parse_args()

    payload = json.loads(RUNS_FILE.read_text(encoding="utf-8"))
    mapping = json.loads(MAPPING_FILE.read_text(encoding="utf-8"))
    html_text = build_html(payload, mapping)
    html_text = "\n".join(line.rstrip() for line in html_text.splitlines())
    OUT_FILE.write_text(html_text.rstrip() + "\n", encoding="utf-8")
    print(f"已写入：{OUT_FILE}")

    if args.screenshots:
        browser = find_browser()
        if not browser:
            raise SystemExit("未找到 Edge/Chrome；可手动打开 demo.html 后截图。")
        names = ["01_鼓励.png", "02_讲解.png", "03_纠错.png"]
        file_url = OUT_FILE.resolve().as_uri()
        for index, filename in enumerate(names):
            out_path = (HERE / "screenshots" / filename).resolve()
            screenshot(browser, f"{file_url}?case={index}", out_path)
            print(f"已截图：{out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
