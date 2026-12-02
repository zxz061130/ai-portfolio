# W10 自定义 MCP 服务器：HSK 词汇工具
# 依赖：python -m pip install "mcp[cli]"
# 运行：python week10_MCP/hsk_mcp_server.py
import os
import csv
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import weekpath  # noqa: E402

weekpath.load_env()

# mcp 2.x 起 FastMCP 改名为 MCPServer，1.x 的导入路径已移除。
try:
    from mcp.server.fastmcp import FastMCP  # mcp 1.x
except ImportError:
    try:
        from mcp.server import MCPServer as FastMCP  # mcp 2.x
    except ImportError:
        raise SystemExit(
            '未找到 MCP 服务端库。请先安装：python -m pip install "mcp[cli]"')

VOCAB = weekpath.data_path('生词表.csv')

mcp = FastMCP('hsk-tools')


def _rows():
    with open(VOCAB, encoding='utf-8') as f:
        return list(csv.DictReader(f))


@mcp.tool()
def hsk_level(word: str) -> str:
    """查询某个词属于 HSK 几级。"""
    for row in _rows():
        if row['词汇'].strip() == str(word).strip():
            return '%s -> %s 级' % (word, row['HSK等级'])
    return '未找到 %s' % word


@mcp.tool()
def list_by_level(level: str) -> str:
    """列出某一 HSK 等级的全部词汇。"""
    out = [row['词汇'] for row in _rows() if row['HSK等级'] == str(level).strip()]
    return '、'.join(out) if out else '该等级暂无词汇'


@mcp.tool()
def count_by_level(level: str) -> str:
    """统计某一 HSK 等级的词汇数量。"""
    n = sum(1 for row in _rows() if row['HSK等级'] == str(level).strip())
    return 'HSK %s 级共 %d 个词' % (level, n)


if __name__ == '__main__':
    mcp.run()
