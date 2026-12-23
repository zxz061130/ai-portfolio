# 华文小助手 · AI 辅助教学作品集

《人工智能在学习环境中的应用与实践》（407P1122，汉语国际教育 A 轨）16 周课程的产出仓库。
每周一个目录，代码可直接运行；离线产物（练习、日志）一并留档，作为学习过程证据。

## 目录

| 目录 / 文件 | 周次 | 内容 |
|---|---|---|
| `week01_环境/hello.py` | W1 | 环境自检，跑通 Python |
| `prompt-library/` | W2 | 教学提示词库（6 类：作文批改、口语任务卡、文化点讲解、生词筛查、语法讲练、课堂活动） |
| `week03_Python/vocab_tool.py` | W3 | 读 `data/生词表.csv`，按 HSK 等级筛选，生成造句与填空挖空练习 |
| `week04_API/` | W4 | 命令行学科问答机器人（API 版）+ 离线自检 + 参数体验表 + 密钥自查表 |
| `week05_本地部署/` | W5 | Ollama 本地部署：环境体检、拉模型、问答、本地 vs 云端对比脚本 |
| `week06_双引擎/` | W6 | `llm.py` 双引擎封装（本地 + 云端，`prefer` 切换、双向回退、多轮记忆）+ 边界测试记录 |
| `week07_RAG/` | W7 | 学科知识库问答器：加载→分块→向量化→检索→llm 生成；出处引用、多轮追问、幻觉对照表 6 组 |
| `第八周提交包/` | W8 | 阶段项目一：`assistant_v1.py` + README + 三问三答 + 互评表 + 发版证据 |
| `第九周提交包/` | W9 | 手写工具调用循环：`get_time` / `calc` / `hsk_level` 三工具 + 3 条调用轨迹 |
| `week10_MCP/` | W10 | 自定义 MCP 服务端（`hsk_level` / `list_by_level` / `count_by_level`）+ 最小客户端 + `mcp_practice.md` |
| `week11_智能体/` | W11 | Plan-then-Execute 四步备课 + 注入实验记录 + M1 会话协议定稿 |
| `week12_低代码/` | W12 | 阶段项目二：HSK4 口语教练（口语转写三段式反馈 + 课文例句 + 需教师复核 + 情绪标签）+ 300 字选型反思 + 平台复现卡 |
| `week13_小游戏/` | W13 | 成语接龙·布虎闯关：48 条词库、6 步通关、3 次机会、L1 布虎形象、L0 降级、3 轮迭代与 M2 定稿 |
| `week14_多模态/` | W14 | 多模态与语音：中秋看图写话 + 秋游语音转写；视觉事实/题面两段式、虎娃 TTS、M3 取消令牌、Capstone 布虎课堂台 |
| `data/` | — | 学科语料：生词表、课文《愚公移山》、等级标准节选 |
| `weekpath.py` | — | 跨周模块导入 / 数据路径 / `.env` 加载的统一入口 |
| `setup_check.py` | — | 提交前自检：检查目录结构、依赖、密钥是否误入版本库 |

## 怎么跑

```bash
# W3：生成练习（无需第三方库）
python week03_Python/vocab_tool.py

# W4：第一次 API 调用（需要 .env 里的密钥）
cp .env.example .env          # 填入 DEEPSEEK_API_KEY
python week04_API/week4_api_bot.py "把字句的教学难点有哪些"
python week04_API/selfcheck_offline.py     # 不用密钥的离线自检

# W5：本地部署（先装 Ollama，再重开终端）
bash week05_本地部署/bin/check_env.sh
bash week05_本地部署/bin/pull_model.sh
bash week05_本地部署/bin/ask.sh "给《愚公移山》出一道 HSK4 阅读题"

# W6：双引擎（本地优先，挂了自动切云端）
python week06_双引擎/llm.py "给《愚公移山》出一道 HSK4 阅读题" --prefer local
python week06_双引擎/llm.py --chat --prefer local        # 多轮，/bye 退出

# W7：RAG（先拉嵌入模型：ollama pull nomic-embed-text）
python week07_RAG/rag_qa.py --ingest                      # 建库（chroma_db 不入库，需本地生成）
python week07_RAG/rag_qa.py "HSK 四级累计词汇量是多少？"     # 检索 + 生成
python week07_RAG/rag_qa.py "…" --show-context             # 看检索到的原文
python week07_RAG/selftest_offline.py                      # 不联网的 42 项自测

# W9：工具调用（模型自己决定调哪个工具）
python 第九周提交包/tool_agent.py
python 第九周提交包/tool_agent.py "帮我算一下 35*24 等于多少"

# W10：MCP（先安装 mcp[cli]；服务端挂起后另开终端跑客户端）
python week10_MCP/hsk_mcp_server.py
python week10_MCP/demo_week10_mcp_client.py

# W11：Plan-then-Execute 四步备课（云端）
python week11_智能体/planner_agent.py --cloud

# W12：阶段项目二（口语教练；需要 .env 里的密钥）
python week12_低代码/speaking_coach.py --demo --prefer api
python week12_低代码/speaking_coach.py --transcript "嗯，我想讲一讲愚公移山的故事。" --prefer api

# W13：直接用浏览器打开（无需服务器、无需密钥）
# week13_小游戏/subject_game.html
# 自动验收（Node 22+ 与本机 Edge/Chrome）：
node week13_小游戏/tests/capture_w13.mjs

# W14：多模态（图像事实/题面 + 语音转写/点评；默认本地）
# 素材：data/pic1.jpg、data/student_speech.mp3；文本 key 放在根 .env
python week14_多模态/multimodal.py
python -m unittest week14_多模态.tests.test_m3_cancel -v
python week14_多模态/tests/verify_w14.py
```

## 依赖

- W1–W3：无第三方依赖
- W4：`pip install openai python-dotenv`
- W5：Ollama（Windows 安装包）+ `pip install requests`
- W6：同上（`openai` + `requests`）
- W7：`pip install langchain langchain-community langchain-chroma langchain-ollama chromadb`
  以及 `ollama pull nomic-embed-text`（274 MB）
- W9：`pip install openai python-dotenv`（W4 已装则无需重复）
- W10：`python -m pip install "mcp[cli]"`
- W11：同 W8（`openai` + `python-dotenv`）
- W12：同 W11（复用 W6 双引擎）；`pip install -r week12_低代码/requirements.txt`
- W13：无第三方运行依赖；直接用浏览器打开 `week13_小游戏/subject_game.html`；`tests/capture_w13.mjs` 需要 Node 22+ 与本机 Edge/Chrome
- W14：复用 W4/W6 的 `openai` + `python-dotenv`；本地图像要 `ollama pull qwen2.5vl:3b`，本地语音要 Windows 中文语音识别器；`pip install -r week14_多模态/requirements.txt`。云路径可选，需自有 `QWEN_API_KEY` / `OPENAI_API_KEY`

## 约定

- **`.env` 永不入库**：`.gitignore` 已排除；仓库里只有 `.env.example` 占位。
- 脚本一律 LF 行尾（`.gitattributes` 强制），避免 Git Bash 报 `$'\r'`。
- 每周产物写到代码包根目录，路径由 `weekpath.py` 统一解析，换目录运行也不会丢文件。
- 向量库 `chroma_db/` 是二进制中间产物，不入库；`python week07_RAG/rag_qa.py --ingest` 可随时重建。
