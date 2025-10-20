from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda, RunnableBranch
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

llm = ChatOpenAI(
    model="deepseek-v3",
    api_key=SecretStr( "sk-f1225886a7d6487ca3130a212595840c"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

# 构造Prompt和链
faq_prompt = PromptTemplate.from_template("请回答用户商品咨询和物流相关问题：{text}")
faq_chain = faq_prompt | llm
fallback_chain = RunnableLambda(lambda _: "暂时无法处理您的请求，马上为您联系人工客服")
# 分支判断
def is_faq(user_input):
    return "商品" in user_input["text"] or "物流" in user_input["text"]

branch_chain = RunnableBranch(
    (is_faq, faq_chain),
    fallback_chain
)
result = branch_chain.invoke({"text": "我前几天买的耳机要退货"})
print(result)