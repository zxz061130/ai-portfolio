# AI 使用披露（W13 布虎版）

## 使用方式

- 课程给的 54 行基线保留在 `versions/00_基线_54行.html`。
- 我先把目标说清楚：保留四条基础判定，做 48 条词库、6 步通关、3 次机会、布虎 L1 三表情、L0 降级与测试。
- AI 编程助手参与：HTML/CSS/JS 的初版重构建议、布虎 SVG 草图、文案与文档草拟、测试脚本骨架。
- 我逐段读过并调整：起点“生龙活虎”、词库内容、6 步目标、3 次机会、情绪分支、图片超时、重开与结束状态。
- 我用真实浏览器跑过 `tests/capture_w13.mjs`，结果 **24/24**，留在 `tests/test_results.json`。

## AI 没有做的事

- 没有生成或调用 API key；本页不联网、不需要密钥。
- 没有从网络下载图片、字体或音频；三张布虎是自绘 SVG。
- 没有使用真实学生数据；成语释义为本地自编简释。
- 没有替代教师做最终教学判断。

## 我能讲清楚的三段

- **结构**：`#coach` 布虎面板、`#stage` 游戏区、`#cultureCard` 成语小卡、`<details>` 验收区。
- **样式**：红金布虎主题、机会印记、双栏响应式、`drift/pop/shake/fall` 动画、`[data-mode="L0"]` 降级。
- **逻辑**：
  - `IDIOMS` / `check()` / `reject()`：48 条词库、五类判定、错误扣机会；
  - `accept()` / `finishWin()` / `finishLose()` / `restart()`：得分、6 步通关、机会耗尽、重开；
  - `showHint()`：找可接成语并给释义；
  - `EMOTION_MAP` / `M2.resolve()` / `showCoach()`：标签 → 布虎帧；
  - `loadCoachImage()` / `enterL0()` / `retryL1()`：超时/失败回退；
  - `playTone()` / `celebrate()`：本机合成音效和通关彩带；
  - `SubjectGame`：自动化验收入口。

## 附件

- 具体改了哪段、为什么：`改动说明.md`
- 三轮目标/结果：`迭代记录.md`
- M2 输入输出边界：`M2_形象驱动服务说明.md`
- 浏览器检查结果与截图：`tests/` 与 `screenshots/`
