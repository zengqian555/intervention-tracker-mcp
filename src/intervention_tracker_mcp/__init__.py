"""眠屿 · 干预跟踪 MCP 服务包入口 (intervention-tracker-mcp)。"""

from .server import mcp


def main():
    mcp.run()


__all__ = ["mcp", "main"]
