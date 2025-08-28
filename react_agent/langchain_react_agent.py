from langchain_openai import ChatOpenAI
from langchain.agents import initialize_agent, AgentType
from langchain.tools import tool
import requests
from langchain.callbacks.base import BaseCallbackHandler

API_KEY = "SH2-UY9Dm9SNpmiXd"


# 打印完整 Prompt
class PrintPromptCallbackHandler(BaseCallbackHandler):
    def on_llm_start(self, serialized, prompts, **kwargs):
        print("\n💬 [Prompt 被调用]")
        for prompt in prompts:
            print("==== Prompt ====")
            print(prompt)
            print("================")

    def on_tool_start(self, serialized, input_str, **kwargs):
        print(f"\n[工具调用] {serialized['name']} with input: {input_str}")

    def on_tool_end(self, output, **kwargs):
        print(f"[工具返回] {output}")

    def on_llm_end(self, response, **kwargs):
        print(f"\n[模型回复] {response.generations[0][0].text.strip()}")

callback_handler = PrintPromptCallbackHandler()

# 1. 定义工具（Tool）
@tool(description="获取指定城市的实时天气信息，比如“成都")
def get_weather(city: str) -> str:
    print("get_weather正在查询天气信息..., city:", city)
    city_clean = city.strip().strip('\"\'')
    url = "https://api.seniverse.com/v3/weather/now.json"
    params = {
        "key": API_KEY,
        "location": city_clean,
        "language": "zh-Hans",
        "unit": "c"
    }
    resp = requests.get(url, params=params)
    if resp.status_code != 200:
        return f"{city} 天气查询失败，状态码 {resp.status_code}"
    data = resp.json()
    weather = data["results"][0]["now"]
    return f"{city} 当前天气：{weather['text']}，温度 {weather['temperature']}℃"


# 2.工具注册
tools = [get_weather]

# 3. 初始化语言模型（LLM）
llm = ChatOpenAI(
    model="deepseek-chat",
    api_key="sk-8b56fd4e643241ab9f13d6d053e7234a",
    base_url="https://api.deepseek.com/",
    callbacks=[callback_handler],
)

# 4. 创建并初始化 Agent
agent = initialize_agent(
    tools=tools,
    llm=llm,
    agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,  # Agent 类型，使用 ReAct agent
    verbose=True
)

# 5. 使用 Agent
if __name__ == "__main__":
    question = "请告诉我成都的天气。"
    result = agent.invoke(question)
    print("Agent 结果：", result)