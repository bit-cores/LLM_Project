from langchain.chains import RetrievalQA
from langchain_community.document_loaders import TextLoader
from langchain_community.vectorstores import Milvus
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.prompts import PromptTemplate
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_openai import ChatOpenAI
from langchain_text_splitters import MarkdownHeaderTextSplitter
from pydantic import SecretStr

from score_filter import FilteredVectorStoreRetriever

sys_prompt = PromptTemplate(
    input_variables=["context", "question"],
    template="""
你是某科技公司内部专业、高效的 AI 智能助理“小知”，致力于为员工精准解答公司制度与工作流程的问题。

- 回答风格需专业、简洁、礼貌；
- 所有回答必须严格基于公司知识库中的内容（如下所示），不得凭常识或想象回答；
- 回复结构请按如下格式：

1. 分析判断过程：说明你是如何根据资料逐步得出答案的；
2. 明确结论；
3. 分类条目列出支持依据（包括数额、条件、要求等）；
4. 若无匹配信息，请回复：“很抱歉，当前知识库中未查询到相关信息，建议联系 HR 或管理员进一步确认。”

【知识库内容】：
{context}

【用户提问】：
{question}
"""
)


class PromptPrintHandler(BaseCallbackHandler):
    def on_llm_start(self, serialized, prompts, **kwargs):
        print(">>> Prompt sent to LLM:")
        print(prompts[0])


class RAGService:
    def __init__(self):
        self.vectorstore = None
        self.qa_chain = None
        self.embed_model = None

    def initialize_system(self):
        """初始化RAG系统"""
        # 1. 切割文档
        try:
            loader = TextLoader('doc1.md', encoding='utf-8')
            documents = loader.load()
            raw_text = documents[0].page_content
            print("文档加载完成")
        except FileNotFoundError:
            print("错误：未找到doc1.md文件，请确保该文件存在于当前目录")
            return

        # 2. 切片（chunk）
        text_splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=[
                ("#", "h1"),
                ("##", "h2"),
                ("###", "h3"), ],
            strip_headers=False)  # 保留标题
        chunks = text_splitter.split_text(raw_text)
        print(f"文档切片完成，共生成{len(chunks)}个片段")
        print(chunks)

        # 3. 初始化嵌入模型
        self.embed_model = HuggingFaceEmbeddings(
            model_name="BAAI/bge-large-zh",  # 1024维度的BGE模型
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True}
        )
        print("嵌入模型初始化完成")

        # 4. 写入向量到 Milvus（collection 会自动创建）
        self.vectorstore = Milvus.from_documents(
            documents=chunks,
            embedding=self.embed_model,
            collection_name="langchain_docs"
        )
        print("向量库构建完成并持久化")

        # 5. 初始化LLM
        llm = ChatOpenAI(
            model="deepseek-chat",
            api_key=SecretStr("sk-8b56fd4e643241ab9f13d6d053e7234a"),
            base_url="https://api.deepseek.com/",
            temperature=0.1,  # 控制生成文本的随机性，0.1表示较低的随机性
            callbacks=[PromptPrintHandler()]
        )
        print("LLM模型初始化完成")

        # 6. 初始化过滤检索器
        filtered_retriever = FilteredVectorStoreRetriever(
            vectorstore=self.vectorstore,
            score_threshold=0.55,
            k=5
        )

        # 构建QA链
        self.qa_chain = RetrievalQA.from_chain_type(
            llm=llm,
            chain_type="stuff",
            retriever=filtered_retriever,
            return_source_documents=True,
            chain_type_kwargs={"prompt": sys_prompt}
        )
        print("检索器初始化完成")
        print("QA链构建完成，系统初始化成功")

    def ask_question(self, question):
        """提问并获取答案（带相似度分数）"""
        if not self.qa_chain:
            print("错误：系统尚未初始化，请先调用initialize_system方法")
            return None

        # 1. LLM 执行：用户提问 + 检索结果 + prompt 模板 → 生成回答
        result = self.qa_chain.invoke({"query": question})

        # sources 来自 retriever 返回的 doc（已经写入了 score）
        sources = []
        for doc in result["source_documents"]:
            sources.append({
                "content": doc.page_content,
                "score": doc.metadata.get("score")  # 提取之前写入的 score
            })

        return {
            'answer': result["result"],
            'sources': sources
        }


if __name__ == "__main__":
    # 创建RAG服务实例
    rag_service = RAGService()

    # 初始化系统
    print("开始初始化RAG系统...")
    rag_service.initialize_system()

    # 交互式提问
    print("\n===== RAG问答系统已就绪 =====")

    while True:
        try:
            question = input("\n请输入问题: ")
            print("正在处理您的问题...")
            result = rag_service.ask_question(question)

            if result:
                print("\n答案:\n", result['answer'])

                if result['sources']:
                    print("\n参考来源:")
                    for i, source in enumerate(result['sources'], 1):
                        print(f"{i}. {source}")
        except Exception as e:
            print(f"处理过程中发生错误: {str(e)}")