from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableParallel
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

llm = ChatOpenAI(
    model="deepseek-v3",
    api_key=SecretStr( "sk-f1225886a7d6487ca3130a212595840c"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

# 英文与德文翻译提示词
prompt_en = PromptTemplate.from_template("请将以下内容翻译为英文，仅返回翻译结果，不需要任何解释：{text}")
prompt_de = PromptTemplate.from_template("请将以下内容翻译为德文，仅返回翻译结果，不需要任何解释：{text}")


# 构建两个子链
en_chain = prompt_en | llm
de_chain = prompt_de | llm

# 并发执行
parallel_chain = RunnableParallel({
    "English": en_chain,
    "German": de_chain
})

result = parallel_chain.invoke({"text": "欢迎参加我们的AI课程！"})

print("英文翻译:", result["English"].content)
print("德文翻译:", result["German"].content)