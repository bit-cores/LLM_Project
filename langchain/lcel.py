from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate

prompt = PromptTemplate.from_template("请将以下内容{text}翻译成英文,只给出答案，不需要多余的内容")
llm =  ChatOpenAI(
    model="deepseek-v3",
    api_key="sk-f1225886a7d6487ca3130a212595840c",
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)
parser = StrOutputParser()

# 用 LCEL 组合链
chain = prompt | llm | parser

# 执行调用
result = chain.invoke({"text": "您好"})
print(result)