# W14 多模态与语音 · 布虎的眼睛和耳朵（zxz 版）

> 主交付：`multimodal_feature.md`（图像 1 次 + 语音 1 次接入，含学科用途、教师复核与合规边界）
>
> 预习单：`预习单回填.md`；Capstone：`Capstone启动盘点.md`；M3：`M3_语音取消令牌.md`
>
> 本版取径：**中秋图 + 小安秋游音频 + 视觉事实/题面两段式 + CancelToken + 虎娃 TTS**。Capstone 主线选 W8 + W13 + W14，不照搬“问答/写作”路线。

## 1. 实际跑通的东西

| 链路 | 输入 | 后端 | 结果 | 证据 |
|---|---|---|---|---|
| 图像事实 | `data/pic1.jpg`（自绘中秋庭院） | 本地 Ollama `qwen2.5vl:3b` | 场景事实草稿，随后人工核对 | `records/image_scene_raw.txt`、`image_meta.json` |
| 题面生成 | 教师核对后的场景事实 | W6 双引擎 LLM（本次 DeepSeek） | HSK4 看图写话题 + 3 条评分要点 | `records/image_scene_reviewed.txt`、`image_exercise.txt` |
| 语音转写 | `data/student_speech.mp3`（28.32 秒自编合成朗读） | Windows 中文识别器，离线 | 4 段转写，平均 confidence 0.31，CER 11.1% | `records/voice_raw.txt`、`voice_meta.json` |
| 口语点评 | ASR 原文 + 参考稿 | W6 双引擎 LLM（DeepSeek） | 识别错误、校正稿、三方面反馈、教师复核点 | `records/voice_feedback.txt` |
| 虎娃 TTS | 一段反馈文字 | `edge-tts`（`zh-CN-YunxiaNeural`） | 14.30 秒预生成样音，本地页面可播放/停止 | `records/tiger_tts_reply.mp3`、`tts_demo.html`、`screenshots/01_M3_虎娃朗读.png` |
| M3 协议 | 无麦克风 | CancelToken + quarantine | 5/5 取消令牌单测通过；真实麦克风 barge-in 未做 | `m3_cancel.py`、`tests/test_m3_cancel.py` |

**本机没有 Qwen Token Plan / OpenAI 多模态真密钥。** 没有伪造 key；云端 `base64 + image_url` 与 Whisper 代码路径保留，填入真 key 后可切；本次实际跑的是本地模型。

## 2. 怎么跑

```bash
# 默认：视觉走 Ollama，语音走 Windows 中文识别器，题面/点评走 W6 双引擎
python week14_多模态/multimodal.py

# 只跑一条
python week14_多模态/multimodal.py --image-only
python week14_多模态/multimodal.py --audio-only

# M3 取消令牌测试
python -m unittest week14_多模态.tests.test_m3_cancel -v

# 交付自检
python week14_多模态/tests/verify_w14.py
```

运行前准备：

1. 根目录 `.env` 填自己的文本 key（本次已配置，不入库）。
2. `ollama pull qwen2.5vl:3b`（本机已拉取）。
3. Windows 安装“中文（简体）”语音识别器；本机使用 `Windows Speech Recognizer 8.0 (zh-CN)`。
4. 云路径可选：填 `QWEN_API_KEY`/`DASHSCOPE_API_KEY` 与 `OPENAI_API_KEY`，并设置 `W14_IMAGE_BACKEND=dashscope`、`W14_ASR_BACKEND=openai`。本次没有真 key，未做云端端到端验证。

打开 [`tts_demo.html`](tts_demo.html) 可播放/停止“虎娃”TTS 样音；它只是 L0 预览，不是实时对话。

## 3. 本版的专业选择

### 图像：先看，后出题

不让视觉模型直接写学生题面，而是：

1. Qwen2.5-VL **只输出事实**（人物、地点、活动、物品、环境）；
2. 教师核对事实：本次模型把人物年龄数错（说“两位老人、一位小孩”，实际一位奶奶、两个孩子），把柚子说成苹果；
3. 把核对稿交给 DeepSeek 出题，且要求**题目只给观察角度、不泄露月饼/茶壶/柚子/桂花树/白兔等答案**。

这样“看”和“写”分开，视觉模型的错误不会直接变成课堂题目。详见 `multimodal_feature.md`。

### 语音：先转写，再点评

ASR 有错字，不能把这些错字当学生的发音/用词错误。LLM 点评先区分 ASR 错字，再给“流利度/词汇/结构”反馈，最后列出需要教师听原音频的点。CER 11.1% 是这份 28.32 秒自编音频的字面错误率，不是学生口语分数。

### 语音形象：复用 W13 布虎

“虎娃”TTS 样音读的是 W14 的口语反馈；页面用 W13 的讲解帧布虎图。W13 的 M2（标签→表情）和 W14 的 M3（这一轮语音还作不作数）不混。

## 4. 素材与隐私

| 文件 | 来源 | 是否含真实学生 |
|---|---|---|
| `data/pic1.jpg` | 自绘 SVG（AI 辅助草图，人工调整） | 否 |
| `data/student_speech.mp3` | 自编文本 + `edge-tts`（`zh-CN-XiaoyiNeural`） | 否；不是真人录音 |
| `assets/student_speech_16k.wav` | 上面 MP3 转码，本地 ASR 用 | 否 |
| `records/tiger_tts_reply.mp3` | 标准 TTS（`zh-CN-YunxiaNeural`），虎娃样音 | 否；无声音克隆 |

- 图像/ASR 本次都在本地处理，未上传第三方。
- 不提交 `.env`；无真实学生姓名、照片、录音、成绩。
- 云端路径保留，但使用前必须脱敏/授权并确认平台数据留存政策。

## 5. 完成度与未完成

- **已完成**：图像 1 次、题面生成、语音 1 次、口语点评、TTS 样音、M3 取消令牌 5/5、预习单、Capstone 盘点。
- **未做**：真实麦克风 barge-in；实时 TTS 端点（现在是预生成音频）；Qwen/Whisper 云端端到端实测（缺 key）；W15 Streamlit 页面本身。
- 不能把预生成 TTS 页冒充“实时对话”，也不能把 M3 单测冒充“课堂麦克风录屏”。

## 6. 文件

```text
week14_多模态/
├── multimodal.py                 # 视觉事实 / 题面 + 语音 / 点评
├── transcribe_windows.ps1        # Windows 中文识别器（分段+confidence）
├── m3_cancel.py                  # CancelToken + quarantine
├── tts_demo.html                 # 虎娃 TTS L0 预览（播放/停止）
├── multimodal_feature.md         # 主交付
├── M3_语音取消令牌.md
├── 预习单回填.md
├── Capstone启动盘点.md
├── AI使用披露.md
├── requirements.txt
├── assets/
│   ├── pic1_midautumn.svg
│   └── student_speech_16k.wav
├── records/
│   ├── image_scene_raw.txt
│   ├── image_scene_reviewed.txt
│   ├── image_scene_used.txt
│   ├── image_exercise.txt
│   ├── image_meta.json
│   ├── voice_raw.txt
│   ├── voice_reference.txt
│   ├── voice_feedback.txt
│   ├── voice_meta.json
│   ├── tiger_tts_reply.mp3
│   └── run_latest.json
├── screenshots/
│   └── 01_M3_虎娃朗读.png
└── tests/
    ├── test_m3_cancel.py
    ├── test_m3_results.txt
    ├── verify_w14.py
    └── verify_results.txt
```

## 7. 验收对照

- [x] 图像 1 次接入；原始事实、教师核对稿、最终题面均保留。
- [x] 语音 1 次接入；原始转写、参考稿、CER、点评、复核点齐全。
- [x] HSK4 学科用途（看图写话、口语反馈）。
- [x] 文档写明合规边界（自编/授权/脱敏/本地优先/教师复核）。
- [x] 预习单：密钥、素材、两个自问自答、Capstone 四行盘点。
- [x] Capstone：布虎课堂台范围、上线方式、README 三节草稿。
- [x] M3：取消令牌 5/5 + L0 TTS 预览；真实麦克风 L2 未做。
- [x] 自检：`verify_w14.py` 通过 **20/20**（结果见 `tests/verify_results.txt`）。
- [ ] Qwen/Whisper 云端实测：缺真 key。

## 8. AI 使用披露

AI 编程助手参与了代码、提示词、文档、自绘 SVG、自编朗读稿和标准 TTS 生成；我实际运行、核对并修正了图像事实/题面/ASR 结果。详见 [`AI使用披露.md`](AI使用披露.md)。
