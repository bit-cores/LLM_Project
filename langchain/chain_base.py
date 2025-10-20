import json

from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

# 初始化模型
llm = ChatOpenAI(
    model="deepseek-chat",
    api_key="sk-8b56fd4e643241ab9f13d6d053e7234a",
    base_url="https://api.deepseek.com/"
)

# 初始化 JSON 输出解析器
parser = JsonOutputParser()
format_instructions = parser.get_format_instructions()

# 定义提示词模板
prompt = PromptTemplate(
    input_variables=["genre"],
    partial_variables={"format_instructions": format_instructions},
    template="""
你是一位电影推荐专家。
请根据以下电影类型推荐一部电影，给出推荐理由，
{format_instructions}
电影类型：{genre}
"""
)

# 创建 LLMChain
chain = LLMChain(
    llm=llm,
    prompt=prompt,
    output_parser=parser
)

# 调用链
response = chain.invoke({"genre": "科幻"})
response_json = json.dumps(response, ensure_ascii=False, indent=2)
# 输出结构化结果
print(response_json)
