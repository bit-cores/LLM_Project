# 高德地图mcp server测试

import asyncio
import sys
import json
from fastmcp import Client
from fastmcp.client import StdioTransport

AMAP_API_KEY = "  "  # 高德地图开放平台API Key


class LoggingStdioTransport(StdioTransport):
    """包装 StdioTransport 来记录所有通信"""
    
    async def send(self, message):
        """记录发送的消息"""
        print("=" * 60)
        print("🚀 发送 -> MCP Server:")
        print(json.dumps(message, ensure_ascii=False, indent=2))
        print("=" * 60)
        return await super().send(message)

    async def receive(self):
        """记录接收的消息"""
        message = await super().receive()
        print("=" * 60)
        print("📥 接收 <- MCP Server:")
        print(json.dumps(message, ensure_ascii=False, indent=2))
        print("=" * 60)
        return message


async def call_amap_stdio():
    # 启动 MCP Server
    transport = LoggingStdioTransport(
        command="npx",
        args=["-y", "@amap/amap-maps-mcp-server"],
        env={"AMAP_MAPS_API_KEY": AMAP_API_KEY},
    )
    
    print("🔌 正在连接高德地图 MCP Server...")
    
    # 测试连接
    client = Client(transport)
    async with client:
        print("✅ 连接成功！正在获取工具列表...")
        
        tools = await client.list_tools()
        print(f"📋 MCP Server 连接成功！可用工具数量: {len(tools)}")
        
        # 尝试调用一个工具来查看更多通信
        if tools:
            first_tool = tools[0]
            print(f"🔧 第一个工具: {first_tool.name}")
            print(f"📝 工具描述: {first_tool.description}")
            
            # 尝试调用工具
            try:
                print(f"🚀 正在调用工具: {first_tool.name}")
                result = await client.call_tool(
                    name=first_tool.name,
                    arguments={"keywords": "北京天安门"}
                )
                print("✅ 工具调用结果:", result)
            except Exception as e:
                print(f"❌ 工具调用失败: {e}")
                print("💡 这可能是正常的，因为工具参数可能不正确")


async def call_amap_sse():
    client = Client(f"https://mcp.amap.com/sse?key={AMAP_API_KEY}")
    async with client:
        tools = await client.list_tools()
        print("可用工具列表：", tools)


if __name__ == "__main__":
    print("🗺️ 高德地图 MCP 客户端测试")
    print("=" * 50)
    print("选择运行模式:")
    print("1. Stdio 模式 (本地进程) - 可以看到详细通信日志")
    print("2. SSE 模式 (远程服务)")

    choice = input("请输入选择 (1 或 2): ").strip()

    if choice == "1":
        print("🚀 运行 Stdio 模式...")
        if sys.platform.startswith("win"):
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        asyncio.run(call_amap_stdio())
    elif choice == "2":
        print("🌐 运行 SSE 模式...")
        asyncio.run(call_amap_sse())
    else:
        print("❌ 无效选择")