import streamlit as st
from rag.rag_service import RAGService

# 页面配置
st.set_page_config(
    page_title="RAG知识库问答",
    page_icon="🤖",
    layout="centered"
)

# 初始化服务
if 'rag_service' not in st.session_state:
    st.session_state.rag_service = RAGService()
    with st.spinner("正在初始化系统..."):
        st.session_state.rag_service.initialize_system()

st.title("🤖 RAG知识库问答")

# 问题输入
question = st.text_input("请输入您的问题:")

# 提问按钮
if st.button("查询") and question:
    with st.spinner("思考中..."):
        result = st.session_state.rag_service.ask_question(question)

        st.write("**回答:**")
        st.write(result['answer'])

        # 显示来源
        if result['sources']:
            with st.expander("查看引用来源"):
                for i, source in enumerate(result['sources'], 1):
                    st.write(f"**来源 {i}:**")
                    st.markdown(f"> 相似度得分：`{source['score']:.2f}`")
                    st.write(source["content"])
                    st.divider()
