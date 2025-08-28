from typing import List
from langchain.chains import RetrievalQA
from langchain_core.callbacks import  CallbackManagerForRetrieverRun
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from langchain_core.vectorstores import VectorStore

# 根据score过滤检索结果的Retriever实现
class FilteredVectorStoreRetriever(BaseRetriever):
    vectorstore: VectorStore
    score_threshold: float = 0.55
    k: int = 5

    def _get_relevant_documents(
        self,
        query: str,
        *,
        run_manager: CallbackManagerForRetrieverRun,
    ) -> List[Document]:
        # 获取带相似度分数的结果
        docs_with_scores = self.vectorstore.similarity_search_with_score(query, k=self.k)

        filtered_docs = []
        for doc, score in docs_with_scores:
            if score < self.score_threshold:
                doc.metadata["score"] = score  # 把 score 写入 metadata
                filtered_docs.append(doc)

        print(f"原始检索到 {len(docs_with_scores)} 个文档，过滤后剩余 {len(filtered_docs)} 个文档")
        return filtered_docs

    async def _aget_relevant_documents(
        self,
        query: str,
        *,
        run_manager: CallbackManagerForRetrieverRun,
    ) -> List[Document]:
        docs_with_scores = await self.vectorstore.asimilarity_search_with_score(query, k=self.k)
        filtered_docs = [
            doc for doc, score in docs_with_scores
            if score < self.score_threshold
        ]
        return filtered_docs