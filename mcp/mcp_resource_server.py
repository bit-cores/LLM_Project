from pathlib import Path
from fastmcp.prompts import PromptMessage
from mcp.types import TextContent
from mcp.server.fastmcp import FastMCP

mcp = FastMCP(name="ResourceDemo")

# 静态资源：从 docs 文件读取使用说明
@mcp.resource(
    uri="help://usage",
    name="UsageGuide",
    description="Usage documentation for the MCP server.",
    mime_type="text/plain",
)
def usage_guide() -> str:
    # 获取当前脚本目录
    base_dir = Path(__file__).parent
    # 拼接到 docs 目录下
    usage_path = base_dir / "docs" / "mcp_usage.md"
    return usage_path.read_text(encoding="utf-8")

# 静态资源：返回应用配置信息
@mcp.resource("config://settings")
def get_config() -> dict:
    """
    Server configuration details.
    """
    return {"version": "1.0.0", "port": 6274, "env": "development"}

# 动态资源：参数化 URI，根据用户名称生成欢迎语
@mcp.resource("greeting://{name}")
def greet_user(name: str) -> str:
    """
    Returns a personalized greeting message.
    """
    return f"Hello, {name}! Welcome to the MCP Server."



if __name__ == "__main__":
    mcp.run(transport="stdio")
