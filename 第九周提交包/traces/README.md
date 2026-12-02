# 3 条调用轨迹

这 3 条是 2026-12-02 用 `deepseek-chat` 实际跑出的记录：

1. `01_hsk_level.md`：单词查询，模型调用 `hsk_level`
2. `02_hsk_and_time.md`：复合问句，模型分两轮调用 `hsk_level` 和 `get_time`
3. `03_calc.md`：算术题，模型调用 `calc`

每条都保留了原始问句、模型原始输出、工具返回和最终回答。
