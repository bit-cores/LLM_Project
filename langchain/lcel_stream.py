from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate

llm = ChatOpenAI(
    model="deepseek-v3",
    api_key="sk-f1225886a7d6487ca3130a212595840c",
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

prompt = PromptTemplate.from_template("{text}")
parser = StrOutputParser()
chain = prompt | llm | parser

stream = chain.stream({"text": "请介绍人工智能的核心技术，不超过150字"})
for chunk in stream:
    print(chunk, end="", flush=True) #流式输出结果