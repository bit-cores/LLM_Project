from langchain_community.chat_models import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.memory import ConversationBufferMemory
from langchain.chains import LLMChain, ConversationChain
from langchain.chains.router import LLMRouterChain, MultiPromptChain
from langchain.chains.router.llm_router import RouterOutputParser
from langchain.chains.router.multi_prompt_prompt import MULTI_PROMPT_ROUTER_TEMPLATE

# 初始化模型
llm = ChatOpenAI(
    model="deepseek-v3",
    api_key="sk-f1225886a7d6487ca3130a212595840c",
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

destinations = [
    {
        "name": "product",
        "description": "处理产品相关问题，如功能介绍、购买建议等",
        "prompt_template": "你是一位产品顾问，请根据历史对话和用户问题提供专业回答：\n{history}\n用户：{input}，不超过100字"
    },
    {
        "name": "logistics",
        "description": "处理订单与物流相关问题，如配送状态、收货信息等",
        "prompt_template": "你是一位物流客服，请根据历史对话和用户问题提供专业回答：\n{history}\n用户：{input}，不超过100字"
    },
    {
        "name": "complaint",
        "description": "处理负面反馈，如用户不满、抱怨、投诉等",
        "prompt_template": "你是一位情绪疏导专员，请根据历史对话和用户问题提供专业回答：\n{history}\n用户：{input}"
    }
]

# 创建子链，绑定记忆
destination_chains = {}
for dest in destinations:
    prompt = PromptTemplate.from_template(dest["prompt_template"])
    memory = ConversationBufferMemory(memory_key="history", return_messages=False)
    chain = LLMChain(llm=llm, prompt=prompt, memory=memory, output_key="text")
    destination_chains[dest["name"]] = chain

# 路由提示模板，填充目的地描述
destinations_str = "\n".join([f"{d['name']}: {d['description']}" for d in destinations])

router_template = MULTI_PROMPT_ROUTER_TEMPLATE.format(destinations=destinations_str)

# 创建路由PromptTemplate，带上RouterOutputParser
router_prompt = PromptTemplate(
    template=router_template,
    input_variables=["input"],
    output_parser=RouterOutputParser(),
)

# 用 from_llm 创建路由链，自动绑定output_parser
router_chain = LLMRouterChain.from_llm(llm=llm, prompt=router_prompt)

# 默认链用 ConversationChain 兜底
default_chain = ConversationChain(llm=llm, output_key="text")

# 组装多路由链
multi_chain = MultiPromptChain(
    router_chain=router_chain,
    destination_chains=destination_chains,
    default_chain=default_chain,
    verbose=True,
)

if __name__ == "__main__":
    queries = [
        "我想买一个吹风机，帮我推荐一下。",
        "我上周买的耳机还没送到，查一下吧"
    ]
    for q in queries:
        print(f"\nuser input: {q}")
        resp = multi_chain.run(q)
        print(f"ai response: {resp}")