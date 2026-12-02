# W10 MCP 实验 3：自定义 HSK 工具

> 实测环境：Windows / Python 3.12 / `mcp 2.3.0`，2026-12-02。  
> 服务端只读本地 `data/生词表.csv`，不访问网络，不需要 API key。

## 1. 配置记录

桌面客户端使用的 `mcpServers` 配置：

```json
{
  "mcpServers": {
    "hsk-tools": {
      "command": "python",
      "args": ["week10_MCP/hsk_mcp_server.py"]
    }
  }
}
```

三个字段：

- `mcpServers`：服务端清单
- `hsk-tools`：服务端名字，可以自己取
- `command` + `args`：客户端怎么把服务端作为子进程拉起来

本机命令行验证时，客户端用 `sys.executable` 的绝对路径启动服务端，避免 `python` 不在 PATH 或版本不一致。stdio 服务端启动后会挂起等待客户端，这不是卡死。

## 2. 调用证据

最小客户端 `demo_week10_mcp_client.py` 的真实输出：

```text
TOOLS: ['hsk_level', 'list_by_level', 'count_by_level']
hsk_level({'word': '把'}) -> 把 -> 3 级
list_by_level({'level': '3'}) -> 把、决定
count_by_level({'level': '3'}) -> HSK 3 级共 2 个词
```

对应两步：

1. **发现**：`session.list_tools()` 返回 3 个工具：`hsk_level`、`list_by_level`、`count_by_level`。
2. **调用**：`session.call_tool("hsk_level", {"word": "把"})` 返回 `把 -> 3 级`；另外两个工具分别返回 3 级词表和数量。

第三个工具 `count_by_level` 是本周新增的：输入 HSK 等级，返回该等级的词数。它和 `list_by_level` 共用同一份 CSV，但输出的是数量，方便做覆盖率/难度评估时直接取数。

## 3. 三者辨析

| | Function Calling | MCP | 普通 API 调用 |
|---|---|---|---|
| 在哪一侧 | 模型侧 | 工具侧协议 | 程序侧 |
| 解决什么 | 模型怎么“点名”调哪个工具 | 工具怎么被统一发现和调用 | 代码怎么直接请求一个服务 |
| 谁定接口 | 模型与应用之间的调用格式 | 工具提供方与使用方之间的协议 | 服务提供方的 API 文档 |
| 本课对应 | W9 `tool_agent.py` | W10 `hsk_mcp_server.py` | W4 `week4_api_bot.py` |
| 一句话 | 模型说“我要查等级” | 查等级的工具长什么样、在哪里 | 代码直接问服务要答案 |

三句话版本：

- **Function Calling** 是模型侧的机制：模型输出工具名和参数，程序负责执行。
- **MCP** 是工具侧的协议：它规定工具怎么被发现、参数怎么描述、调用怎么传，换客户端不用重写一套适配。
- **普通 API 调用** 是程序侧的直接请求：代码知道 URL 和参数，直接请求某个服务，不需要模型来决定调哪个工具。

> 注意：MCP 是 Model Context Protocol（模型上下文协议），不是“模型压缩/量化”。后者是 W5 的 Quantization。

## 4. 安全边界

- 服务端只读本地 CSV，不发网络请求。
- 没有 API key，没有 `.env` 入仓。
- 接第三方 MCP 前先看它要读什么、能不能联网；服务端不等于可信端。
