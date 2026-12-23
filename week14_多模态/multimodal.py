# -*- coding: utf-8 -*-
"""W14 多模态（zxz 版）：视觉事实 → 教师复核 → 看图写话题；语音 → ASR → 口语点评。

和常见“视觉模型直接出题”不同，这里把图像链路拆成两步：
  1) Qwen2.5-VL 只负责看，输出“场景事实”；
  2) 教师核对事实后，再由 W6 双引擎 LLM 写 HSK4 题面与评分要点。
这样错误的事实不会直接变成课堂题目。

默认本地、无云端多模态 key 也能跑：
  视觉：Ollama qwen2.5vl:3b
  语音：Windows 中文语音识别器（分段带 confidence）
  文本：W6 双引擎 DeepSeek（失败回退本地）

用法：
  python week14_多模态/multimodal.py
  python week14_多模态/multimodal.py --image-only
  python week14_多模态/multimodal.py --audio-only
"""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import weekpath  # noqa: E402

weekpath.load_env()

WEEK06 = ROOT / "week06_双引擎"
if str(WEEK06) not in sys.path:
    sys.path.insert(0, str(WEEK06))
from llm import LLM  # noqa: E402

WEEK14 = Path(__file__).resolve().parent
DATA = ROOT / "data"
ASSETS = WEEK14 / "assets"
RECORDS = WEEK14 / "records"

VISION_PROMPT = (
    "你是一名国际中文教师。请只根据这张图片，用简洁的中文列出事实，不要写成作文，也不要编造图片里没有的东西。"
    "请按以下项目回答：时间或节日猜测；地点；人物（几位、老人还是小孩）；他们分别在做什么；"
    "桌上的食物和物品；院子里的环境细节；你判断的依据。"
)

EXERCISE_PROMPT_TEMPLATE = """你是一名国际中文教师。下面的“图片事实”是教师核对过的，供你出题用，**不要直接抄进题目**。
请据此为HSK4学生出一道“看图写话”练习题，并给出3条评分要点。

要求：
- 题目只给观察任务和写作要求，不要把事实逐条列进题目，不要泄露“月饼、茶壶、柚子、桂花树、白兔”等答案。
- 可以用“图中有哪些人？他们在哪里？正在做什么？桌上可能有什么？”这类问题引导学生观察。
- 题目要求80—120字。
- 3条评分要点分别关注内容、语言、结构；评分要点可以写教师核对时的关键词。
- 只输出【题目】和【评分要点】两部分，不要写范文。

【图片事实（教师核对稿）】
{facts}
"""

COACH_PROMPT_TEMPLATE = """你是一名HSK4口语教师。下面是一个自编口语练习的 ASR 原始转写和朗读参考稿。
这段音频是自编文本 + 合成语音，不是真实学生录音；但请按一次口语练习来分析。

要求：
1. 先指出 ASR 原始转写中哪些字明显是识别错误，不要把这些错误算成学习者错误。
2. 给出一份“合理校正稿”，不确定的字用[?]标出。
3. 从流利度、词汇、结构三方面各给1条具体反馈（面向HSK4），不要打分。
4. 最后列“需要教师听原音频复核”的点。
5. 不编造音频中未出现的信息。
6. 总长度控制在 700 字以内，不要重复整篇参考稿。

【ASR原始转写】
{raw}
"""


def _key(name: str) -> str:
    value = (os.getenv(name) or "").strip()
    if len(value) < 20 or any(ord(ch) > 127 for ch in value):
        return ""
    return value


def image_engine() -> str:
    wanted = (os.getenv("W14_IMAGE_BACKEND") or "auto").strip().lower()
    if wanted in ("local", "ollama"):
        return "local"
    if wanted == "dashscope":
        return "dashscope"
    return "dashscope" if (_key("QWEN_API_KEY") or _key("DASHSCOPE_API_KEY")) else "local"


def asr_engine() -> str:
    wanted = (os.getenv("W14_ASR_BACKEND") or "auto").strip().lower()
    if wanted in ("local", "windows", "windows-speech"):
        return "windows"
    if wanted == "openai":
        return "openai"
    return "openai" if _key("OPENAI_API_KEY") else "windows"


# ---------------------------------------------------------------------------
# 图像：先做事实提取（视觉调用）；题面在这里不做，由 scene_to_exercise() 用 LLM
# ---------------------------------------------------------------------------
def _local_vision(image_path: str | Path) -> tuple[str, str]:
    import requests

    host = os.getenv("LOCAL_HOST", "127.0.0.1:11434")
    model = os.getenv("W14_LOCAL_VISION_MODEL", "qwen2.5vl:3b")
    body = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": VISION_PROMPT,
                "images": [base64.b64encode(Path(image_path).read_bytes()).decode()],
            }
        ],
        "stream": False,
        "options": {"temperature": 0.1, "num_predict": 500, "num_ctx": 4096},
    }
    response = requests.post(
        f"http://{host}/api/chat",
        json=body,
        timeout=float(os.getenv("W14_VISION_TIMEOUT", "900")),
    )
    if response.status_code >= 400:
        raise RuntimeError(f"Ollama 视觉调用失败（{response.status_code}）：{response.text[:400]}")
    text = (response.json().get("message", {}).get("content") or "").strip()
    if not text:
        raise RuntimeError("视觉模型返回空内容")
    return text, model


def _cloud_vision(image_path: str | Path) -> tuple[str, str]:
    import openai

    key = _key("DASHSCOPE_API_KEY") or _key("QWEN_API_KEY")
    if not key:
        raise RuntimeError("未配置 DASHSCOPE_API_KEY / QWEN_API_KEY，图像云端功能不可用")
    base_url = (
        os.getenv("DASHSCOPE_BASE_URL")
        or os.getenv("QWEN_BASE_URL")
        or "https://dashscope.aliyuncs.com/compatible-mode/v1"
    )
    model = os.getenv("VISION_MODEL", "qwen4-max")
    mime = mimetypes.guess_type(str(image_path))[0] or "image/jpeg"
    image = base64.b64encode(Path(image_path).read_bytes()).decode()
    client = openai.OpenAI(base_url=base_url, api_key=key)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": VISION_PROMPT},
                    {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{image}"}},
                ],
            }
        ],
        max_tokens=500,
        temperature=0.1,
    )
    text = (response.choices[0].message.content or "").strip()
    if not text:
        raise RuntimeError("视觉模型返回空内容")
    return text, model


def image_to_scene(image_path: str | Path) -> dict:
    """图像 → 场景事实（视觉调用）。不在这里直接生成学生题面。"""
    image_path = Path(image_path)
    if not image_path.exists():
        raise FileNotFoundError(f"未找到教学图片：{image_path}")
    engine = image_engine()
    started = time.time()
    if engine == "dashscope":
        facts, model = _cloud_vision(image_path)
    else:
        facts, model = _local_vision(image_path)
    return {
        "task": "image_to_scene",
        "backend": engine,
        "model": model,
        "image": str(image_path.relative_to(ROOT)).replace("\\", "/"),
        "prompt": VISION_PROMPT,
        "output": facts,
        "seconds": round(time.time() - started, 2),
    }


def scene_to_exercise(facts: str) -> dict:
    """核对过的场景事实 → HSK4 看图写话题 + 评分要点。"""
    llm = LLM()
    prefer = os.getenv("W14_LLM_PREFER", "api")
    answer = llm.ask(
        EXERCISE_PROMPT_TEMPLATE.format(facts=facts.strip()),
        prefer=prefer,
        max_tokens=700,
        temperature=0.3,
    )
    return {
        "task": "scene_to_exercise",
        "backend": llm.last.get("engine", prefer),
        "prefer": prefer,
        "seconds": round(llm.last.get("seconds", 0), 2),
        "output": answer.strip(),
    }


# ---------------------------------------------------------------------------
# 语音：本地 Windows 识别器（JSON 分段） / 可选云端 Whisper
# ---------------------------------------------------------------------------
def to_16k_wav(source: str | Path, destination: str | Path) -> Path:
    try:
        import av
    except ImportError as exc:
        raise RuntimeError("本地 ASR 需要 16k WAV；请安装 av 或先自行转码") from exc

    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    resampler = av.audio.resampler.AudioResampler(format="s16", layout="mono", rate=16000)
    with av.open(str(source)) as container, wave.open(str(destination), "wb") as target:
        target.setnchannels(1)
        target.setsampwidth(2)
        target.setframerate(16000)
        for frame in container.decode(container.streams.audio[0]):
            for out_frame in resampler.resample(frame):
                target.writeframes(out_frame.to_ndarray().tobytes())
    return destination


def _windows_transcribe(audio_path: str | Path, wav_path: str | Path | None = None) -> dict:
    if platform.system() != "Windows":
        raise RuntimeError("本机 ASR 后备方案仅支持 Windows 中文语音识别器")
    helper = WEEK14 / "transcribe_windows.ps1"
    if not helper.exists():
        raise FileNotFoundError(f"缺少本地识别脚本：{helper}")
    powershell = shutil.which("powershell.exe") or "powershell.exe"
    wav = Path(wav_path) if wav_path else ASSETS / "student_speech_16k.wav"
    if not wav.exists():
        wav = ASSETS / f"{Path(audio_path).stem}_16k.wav"
        to_16k_wav(audio_path, wav)
    with tempfile.TemporaryDirectory(prefix="w14zxz_asr_") as temp_dir:
        out = Path(temp_dir) / "segments.json"
        completed = subprocess.run(
            [
                powershell,
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(helper),
                "-AudioWav",
                str(wav),
                "-OutJson",
                str(out),
            ],
            capture_output=True,
            text=True,
            timeout=300,
        )
        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout or "").strip()
            raise RuntimeError(
                "Windows 中文语音识别失败。请确认系统已安装“中文(简体)”语音识别器；"
                f"详情：{detail[:500]}"
            )
        payload = json.loads(out.read_text(encoding="utf-8-sig")) if out.exists() else {}
    segments = payload.get("segments") or []
    text = "\n".join(str(item.get("text", "")).strip() for item in segments if item.get("text"))
    if not text:
        raise RuntimeError("Windows 语音识别器没有返回文本")
    return {
        "engine": payload.get("engine", "Windows Speech Recognizer 8.0 (zh-CN)"),
        "segments": segments,
        "text": text,
        "avg_confidence": round(
            sum(float(item.get("confidence", 0)) for item in segments) / len(segments), 3
        ),
    }


def speech_to_text(audio_path: str | Path, wav_path: str | Path | None = None) -> dict:
    """音频 → 分段转写记录。"""
    import openai

    audio_path = Path(audio_path)
    if not audio_path.exists():
        raise FileNotFoundError(f"未找到音频：{audio_path}")
    engine = asr_engine()
    started = time.time()
    if engine == "openai":
        key = _key("OPENAI_API_KEY")
        if not key:
            raise RuntimeError("未配置 OPENAI_API_KEY，语音云端转写不可用")
        client = openai.OpenAI(api_key=key)
        with audio_path.open("rb") as audio_file:
            response = client.audio.transcriptions.create(
                model=os.getenv("ASR_MODEL", "whisper-1"), file=audio_file
            )
        text = (getattr(response, "text", "") or "").strip()
        meta = {"engine": os.getenv("ASR_MODEL", "whisper-1"), "segments": [], "text": text}
    else:
        meta = _windows_transcribe(audio_path, wav_path)
    if not meta["text"]:
        raise RuntimeError("语音转写返回空内容")
    return {
        "task": "speech_to_text",
        "backend": engine,
        "model": meta["engine"],
        "audio": str(audio_path.relative_to(ROOT)).replace("\\", "/"),
        "segments": meta.get("segments", []),
        "avg_confidence": meta.get("avg_confidence"),
        "output": meta["text"],
        "seconds": round(time.time() - started, 2),
    }


def voice_coach(raw_text: str, reference_text: str = "") -> dict:
    llm = LLM()
    prefer = os.getenv("W14_LLM_PREFER", "api")
    prompt = COACH_PROMPT_TEMPLATE.format(raw=raw_text.strip())
    if reference_text:
        prompt += f"\n【朗读参考稿（供核对，不要直接抄成反馈）】\n{reference_text.strip()}\n"
    answer = llm.ask(prompt, prefer=prefer, max_tokens=1400, temperature=0.3)
    return {
        "task": "voice_feedback",
        "backend": llm.last.get("engine", prefer),
        "prefer": prefer,
        "seconds": round(llm.last.get("seconds", 0), 2),
        "output": answer.strip(),
    }


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _strip_output(item: dict) -> dict:
    return {k: v for k, v in item.items() if k != "output"}


def run(image: str | Path, audio: str | Path, record_dir: str | Path, do_image: bool, do_audio: bool,
        use_raw_scene: bool = False) -> dict:
    record_dir = Path(record_dir)
    record_dir.mkdir(parents=True, exist_ok=True)
    result = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "items": []}

    if do_image:
        try:
            scene = image_to_scene(image)
        except FileNotFoundError as exc:
            print(f"跳过图像：{exc}")
        else:
            result["items"].append(scene)
            _write(record_dir / "image_scene_raw.txt", scene["output"])
            reviewed = RECORDS / "image_scene_reviewed.txt"
            if not use_raw_scene and reviewed.exists():
                facts = reviewed.read_text(encoding="utf-8")
                scene_source = "teacher_reviewed"
            else:
                facts = scene["output"]
                scene_source = "ai_raw"
            exercise = scene_to_exercise(facts)
            exercise["scene_source"] = scene_source
            result["items"].append(exercise)
            _write(record_dir / "image_scene_used.txt", facts.strip())
            _write(record_dir / "image_exercise.txt", exercise["output"])
            _write(
                record_dir / "image_meta.json",
                json.dumps(
                    {
                        "vision": _strip_output(scene),
                        "exercise": _strip_output(exercise),
                        "scene_source": scene_source,
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
            )
            print("【AI 看图事实】\n", scene["output"])
            print(f"【题面来源：{scene_source}】\n", exercise["output"])

    if do_audio:
        try:
            voice = speech_to_text(audio)
        except FileNotFoundError as exc:
            print(f"跳过语音：{exc}")
        else:
            result["items"].append(voice)
            _write(record_dir / "voice_raw.txt", voice["output"])
            _write(
                record_dir / "voice_meta.json",
                json.dumps(
                    {k: v for k, v in voice.items() if k != "output"},
                    ensure_ascii=False,
                    indent=2,
                ),
            )
            print("【语音转写】\n", voice["output"])
            reference_path = RECORDS / "voice_reference.txt"
            reference = reference_path.read_text(encoding="utf-8") if reference_path.exists() else ""
            try:
                feedback = voice_coach(voice["output"], reference)
            except Exception as exc:  # noqa: BLE001
                print(f"语音点评失败：{exc}")
            else:
                result["items"].append(feedback)
                _write(record_dir / "voice_feedback.txt", feedback["output"])
                print("【虎娃点评草稿】\n", feedback["output"])

    _write(record_dir / "run_latest.json", json.dumps(result, ensure_ascii=False, indent=2))
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="W14 zxz 版：图像事实 / 题面 + 语音转写 / 口语点评")
    parser.add_argument("--image", default=str(DATA / "pic1.jpg"))
    parser.add_argument("--audio", default=str(DATA / "student_speech.mp3"))
    parser.add_argument("--record-dir", default=str(RECORDS))
    parser.add_argument("--image-only", action="store_true")
    parser.add_argument("--audio-only", action="store_true")
    parser.add_argument("--use-raw-scene", action="store_true", help="不复用教师核对稿，直接用视觉原始事实")
    args = parser.parse_args()
    result = run(
        args.image,
        args.audio,
        args.record_dir,
        do_image=not args.audio_only,
        do_audio=not args.image_only,
        use_raw_scene=args.use_raw_scene,
    )
    print("\n完成，记录已写入：", args.record_dir)
    print("本次任务数：", len(result["items"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
