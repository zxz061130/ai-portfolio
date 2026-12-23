# -*- coding: utf-8 -*-
"""W14 zxz 版交付前自检（不调用 LLM、不联网）。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
W14 = ROOT / "week14_多模态"


def check(condition: bool, name: str, detail: str = "") -> bool:
    print(("PASS" if condition else "FAIL") + f"  {name}" + (f"  {detail}" if detail else ""))
    return condition


def main() -> int:
    results: list[bool] = []
    pic = ROOT / "data" / "pic1.jpg"
    audio = ROOT / "data" / "student_speech.mp3"
    tts = W14 / "records" / "tiger_tts_reply.mp3"

    results.append(check(pic.exists(), "data/pic1.jpg 存在"))
    results.append(check(pic.exists() and pic.read_bytes()[:2] == b"\xff\xd8", "pic1.jpg 是 JPEG"))
    results.append(check(pic.exists() and pic.stat().st_size > 50_000, "pic1.jpg 体积正常", f"{pic.stat().st_size if pic.exists() else 0} B"))
    results.append(check(audio.exists(), "data/student_speech.mp3 存在"))
    results.append(check(audio.exists() and audio.stat().st_size > 100_000, "student_speech.mp3 体积正常", f"{audio.stat().st_size if audio.exists() else 0} B"))
    results.append(check(tts.exists() and tts.stat().st_size > 50_000, "虎娃 TTS 样音存在", f"{tts.stat().st_size if tts.exists() else 0} B"))

    if audio.exists():
        try:
            import av

            with av.open(str(audio)) as container:
                duration = container.duration / av.time_base
            results.append(check(20 <= duration <= 30, "朗读音频 20–30 秒", f"{duration:.2f}s"))
        except Exception as exc:  # noqa: BLE001
            results.append(check(False, "读取音频时长", str(exc)))

    required = [
        W14 / "multimodal.py",
        W14 / "transcribe_windows.ps1",
        W14 / "m3_cancel.py",
        W14 / "tts_demo.html",
        W14 / "multimodal_feature.md",
        W14 / "M3_语音取消令牌.md",
        W14 / "预习单回填.md",
        W14 / "Capstone启动盘点.md",
        W14 / "AI使用披露.md",
        W14 / "assets" / "pic1_midautumn.svg",
        W14 / "assets" / "student_speech_16k.wav",
        W14 / "records" / "image_scene_raw.txt",
        W14 / "records" / "image_scene_reviewed.txt",
        W14 / "records" / "image_scene_used.txt",
        W14 / "records" / "image_exercise.txt",
        W14 / "records" / "image_meta.json",
        W14 / "records" / "voice_raw.txt",
        W14 / "records" / "voice_reference.txt",
        W14 / "records" / "voice_feedback.txt",
        W14 / "records" / "voice_meta.json",
        W14 / "records" / "run_latest.json",
        W14 / "screenshots" / "01_M3_虎娃朗读.png",
        W14 / "tests" / "test_m3_cancel.py",
        W14 / "tests" / "test_m3_results.txt",
        W14 / "tests" / "verify_w14.py",
    ]
    missing = [str(p.relative_to(ROOT)) for p in required if not p.exists()]
    results.append(check(not missing, "W14 必需文件齐全", f"缺 {missing}" if missing else ""))

    scene = (W14 / "records" / "image_scene_raw.txt").read_text(encoding="utf-8")
    exercise = (W14 / "records" / "image_exercise.txt").read_text(encoding="utf-8")
    feedback = (W14 / "records" / "voice_feedback.txt").read_text(encoding="utf-8")
    results.append(check("中秋节" in scene, "图像原始事实含中秋"))
    results.append(check("奶奶" in (W14 / "records" / "image_scene_reviewed.txt").read_text(encoding="utf-8"), "教师核对稿含奶奶"))
    results.append(check("题目" in exercise and "评分要点" in exercise, "最终题面含题目与评分要点"))
    results.append(check("不" not in exercise.split("观察提示")[1].split("写作要求")[0], "题目观察提示不直接给答案"))
    results.append(check("流利度" in feedback and "教师" in feedback, "口语点评含流利度与教师复核"))
    results.append(check("取消令牌" in (W14 / "M3_语音取消令牌.md").read_text(encoding="utf-8"), "M3 文档含取消令牌"))
    results.append(check("quarantine" in (W14 / "m3_cancel.py").read_text(encoding="utf-8"), "M3 代码含隔离区"))
    results.append(check("两个自问自答" in (W14 / "预习单回填.md").read_text(encoding="utf-8"), "预习单含两个自问自答"))
    results.append(check("布虎课堂台" in (W14 / "Capstone启动盘点.md").read_text(encoding="utf-8"), "Capstone 含布虎课堂台"))
    results.append(check("播放" in (W14 / "tts_demo.html").read_text(encoding="utf-8"), "TTS 预览含播放按钮"))
    results.append(check("小安" in (W14 / "records" / "voice_reference.txt").read_text(encoding="utf-8"), "语音参考稿含小安"))

    run_latest = W14 / "records" / "run_latest.json"
    payload = json.loads(run_latest.read_text(encoding="utf-8"))
    tasks = {item.get("task") for item in payload.get("items", [])}
    results.append(check(
        {"image_to_scene", "scene_to_exercise", "speech_to_text", "voice_feedback"} <= tasks,
        "最近一次运行含图像事实、题面、语音与点评",
        str(sorted(tasks)),
    ))

    passed = sum(results)
    print(f"\nW14 zxz 自检：{passed}/{len(results)} 通过")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
