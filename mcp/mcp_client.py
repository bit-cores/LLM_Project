import asyncio
import sys
from fastmcp import Client


async def test_tools():
    async with Client("mcp_server.py") as client:
        result_add = await client.call_tool("add", {"a": 5, "b": 3})
        print("add result:", result_add.data)

async def list_resources():
    async with Client("mcp_resource_server.py") as client:
        resources = await client.list_resources()
        print("Available Resources:")
        for resource in resources:
            print(resource.uri)


async def test_resource():
    async with Client("mcp_resource_server.py") as client:
        # 调用静态资源
        usage_guide = await client.read_resource("help://usage")
        print("Usage Guide:", usage_guide[0].text)

        # 调用动态资源
        name = "Alice"
        greeting = await client.read_resource(f"greeting://{name}")
        print("Greeting:", greeting[0].text)

async def test_prompt():
    async with Client("mcp_server.py") as client:
        prompts = await client.list_prompts()
        print("prompts",prompts)
        prompt = await client.get_prompt("explain concept", {"topic": "quantum computing"})
        print("Generated Prompt:", prompt.messages[0].content.text)

if __name__ == "__main__":
    # asyncio.run(main())
    if sys.platform.startswith("win"):
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())  # 关键修复
    asyncio.run(test_tools())
