from pathlib import Path

from mcp.server.fastmcp import FastMCP
from fastmcp.prompts import PromptMessage
from mcp.types import TextContent


mcp = FastMCP("Mcp-Server-")

@mcp.tool()
def add(a: int, b: int) -> int:
    result = a + b
    print(f"Tool 'add' returned result: {result}")
    return result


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
    config = {"version": "1.0.0", "port": 6274, "env": "development"}
    print(f"Resource 'config://settings' returned: {config}")
    return config

# 动态资源：参数化 URI，根据用户名称生成欢迎语
@mcp.resource("greeting://{name}")
def greet_user(name: str) -> str:
    greeting = f"Hello, {name}! Welcome to the MCP Server."
    print(f"Resource 'greeting://{name}' returned: {greeting}")
    return greeting

@mcp.prompt(name="explain concept")
def ask_about_topic(topic: str) -> PromptMessage:
    content = f"Can you please explain the concept of '{topic}'?"
    prompt_message = PromptMessage(role="user", content=TextContent(type="text", text=content))
    print(f"Prompt 'explain concept' generated: {content}")
    return prompt_message


if __name__ == "__main__":
    print("Starting MCP server with stdio transport")
    # mcp.run()
    mcp.run(transport="stdio")
