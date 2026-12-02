# W10 · MCP 与工具生态

自定义一个 stdio MCP 服务端，把 HSK 词表暴露成 3 个工具；再用最小客户端完成“发现 → 调用”。

## 文件

- `hsk_mcp_server.py`：MCP 服务端，`hsk_level` / `list_by_level` / `count_by_level`
- `demo_week10_mcp_client.py`：最小客户端，列出工具并调用 3 个工具
- `mcp_practice.md`：配置记录、调用证据、三者辨析

## 安装

```bash
python -m pip install "mcp[cli]"
```

## 运行

先单独启动服务端（会挂起等待客户端，这是正常的）：

```bash
python week10_MCP/hsk_mcp_server.py
```

另开一个终端跑客户端：

```bash
python week10_MCP/demo_week10_mcp_client.py
```

## 实测输出

```text
TOOLS: ['hsk_level', 'list_by_level', 'count_by_level']
hsk_level({'word': '把'}) -> 把 -> 3 级
list_by_level({'level': '3'}) -> 把、决定
count_by_level({'level': '3'}) -> HSK 3 级共 2 个词
```

完整配置、调用证据和三者辨析见 `mcp_practice.md`。

## 安全

服务端只读本地 `data/生词表.csv`，不发网络请求；不需要 API key。
