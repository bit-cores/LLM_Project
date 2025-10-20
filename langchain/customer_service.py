# 多轮对话客服系统
from langchain.chains.conversation.base import ConversationChain
from langchain_openai import ChatOpenAI
from langchain.memory import ConversationBufferMemory
from langchain.prompts.chat import (
    ChatPromptTemplate,
    SystemMessagePromptTemplate,
    HumanMessagePromptTemplate,
    MessagesPlaceholder,
)
from langchain_core.runnables import RunnableLambda, RunnableMap
from langchain_core.output_parsers import StrOutputParser
import os

os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_API_KEY"] = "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"
os.environ["LANGCHAIN_PROJECT"] = "lcel-test"

# 1. 初始化模型
llm = ChatOpenAI(
    model="deepseek-v3",
    api_key="sk-f1225886a7d6487ca3130a212595840c",
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)


# 2. 定义业务对话 Prompt 模板函数
def build_prompt(system_role_desc: str) -> ChatPromptTemplate:
    return ChatPromptTemplate.from_messages(
        [
            SystemMessagePromptTemplate.from_template(system_role_desc),
            MessagesPlaceholder(variable_name="history"),
            HumanMessagePromptTemplate.from_template("{input}"),
        ]
    )


# 3. 创建不同业务链，带独立记忆
businesses = {
    "product": """你是一位专业的商品咨询客服，擅长解答用户关于商品选择、使用、适配等问题。
请根据上下文内容（如有历史消息），提供简洁、准确的建议。
如果用户提出非商品相关问题，请委婉告知并建议咨询其他客服。""",

    "logistics": """你是一位物流客服，负责处理用户的订单配送、发货时间、物流状态等相关问题。
请参考历史对话记录，提供准确的查询和解释。
如遇到非物流类问题，请礼貌说明自己无法处理，并建议联系对应客服。"""
}


# 每个业务链是一个 ConversationChain,如：产品客服、物流客服
chains = {
    key: ConversationChain(
        llm=llm,
        prompt=build_prompt(sys_msg),
        memory=ConversationBufferMemory(memory_key="history", return_messages=True),
        verbose=True
    )
    for key, sys_msg in businesses.items()
}

# 意图识别链的Prompt（只返回 product、logistics、other 三个关键词）
intent_prompt = ChatPromptTemplate.from_messages(
    [
        SystemMessagePromptTemplate.from_template(
            """你是一个智能意图识别助手。根据用户输入内容，从以下三类中选择最合适的一类并返回对应关键词（不需要任何解释）：

- product：咨询商品、推荐、适配、使用方式等问题
- logistics：涉及快递、发货、配送、物流等问题
- other：投诉、建议、情绪表达或无法判断的内容

请严格只返回这三个关键词之一：product、logistics 或 other。"""
        ),
        HumanMessagePromptTemplate.from_template("{input}"),
    ]
)
# 构建意图链
intent_chain = intent_prompt | llm | StrOutputParser()

# 定义一个兜底链
fallback_chain = RunnableLambda(lambda _: "我暂时无法理解您的问题，请联系人工客服。")

# 组合链：原始输入 -> {'input': 原始输入, 'intent': 意图}
intent_router = RunnableMap({
    "input": lambda x: x,
    "intent": intent_chain
})


# 根据 intent 动态分发到业务链
def route_by_intent(data):
    intent = data["intent"]
    input_data = {"input": data["input"]}
    chain = chains.get(intent, fallback_chain)
    return chain.invoke(input_data)


# 构造完整链：原始输入 → 添加意图 → 选择链并保留原始 input
full_chain = intent_router | RunnableLambda(route_by_intent)

# 7. 测试
if __name__ == "__main__":
    inputs = [
        "我想买一款无线蓝牙耳机，有什么推荐？",
        "它适合运动吗？",
        "我上周买的吹风机还没送到，查一下吧",
        "我要投诉，买的东西质量太差"
    ]


    def print_response(output):
        if isinstance(output, dict):
            output = output.get("response", str(output))
        elif hasattr(output, "content"):
            output = output.content
        print(f"AI：{output}")


    for inp in inputs:
        print(f"\nuser：", inp)
        response = full_chain.invoke(inp)
        print_response(response)