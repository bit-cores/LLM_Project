from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langgraph.constants import END
from pydantic import SecretStr
from  data_fetch_agent import data_fetch_node
from report_agent import report_node
from analysis_agent import analysis_node
from state2 import SupervisorState
from langgraph.graph import StateGraph, START
from langgraph.types import Command
from PIL import Image as PILImage
import matplotlib.pyplot as plt
from io import BytesIO

# 初始化模型
llm = ChatOpenAI(
        model="deepseek-chat",
        api_key=SecretStr("sk-8b56fd4e643241ab9f13d6d053e7234a"),
        base_url="https://api.deepseek.com/",
        streaming=False
    )

# 定义supervisor提示词模板
supervisor_prompt = ChatPromptTemplate.from_template("""
你是一个主管 Agent，负责根据整个状态调度下游三个子 Agent：
- data_fetch：获取股票行情、分析师评级和新闻情绪数据
- analysis：对已获取的数据做技术和情绪分析
- report：撰写最终报告

调度逻辑必须严格遵循以下顺序：
1. 首先，检查是否有错误。如果有错误，立即终止工作流（返回END）。
2. 如果data_fetch尚未完成，调用data_fetch Agent。
3. 如果data_fetch已完成但analysis尚未完成，调用analysis Agent。
4. 如果analysis已完成但report尚未生成，调用report Agent。
5. 如果report已生成，终止工作流（返回END）。

只需输出一个 JSON，包含字段 next_agent，其值为 data_fetch、analysis、report 或 END。

用户问题：{user_question}
当前状态：
- 股票代码: {stock_symbol}
- fetch_data 是否已完成: {has_fetch_data}
- analysis 是否已完成: {has_analysis}
- report 是否已生成: {has_report}
- 是否出错: {has_error}
""")


def supervisor_node(state: SupervisorState) -> Command:
    """supervisor节点逻辑 - 提示词驱动"""
    print('supervisor节点执行')
    
    # 检查是否有错误
    if state.error:
        return Command(update={"error": state.error}, goto="__end__")

    print("supervisor_node: ")
    # 获取用户最新的问题
    user_question = state.messages[-1].content
    print("user_question:", user_question)
    # 调用模型决定下一步操作
    chain = supervisor_prompt | llm | JsonOutputParser()
    response = chain.invoke({
        "user_question": user_question,
        "stock_symbol": state.stock_symbol,
        "has_fetch_data": bool(state.fetch_data and state.fetch_data.analyst_recommendations),
        "has_analysis": bool(state.analysis and state.analysis.recommendations),
        "has_report": bool(state.report and state.report.full_report),
        "has_error": bool(state.error)
    })
    print("supervisor响应:", response)
    
    # 返回命令
    next_agent = response.get("next_agent", "END")
    if next_agent == "END" or next_agent == "__end__":
        return Command(goto=END)
    
    print(f"分配任务给{next_agent}_agent")
    return Command(goto=next_agent)

# 创建工作流
def compile_workflow():
    print('创建supervisor工作流')
    builder = StateGraph(SupervisorState)
    builder.add_node("supervisor", supervisor_node)
    builder.add_node("data_fetch", data_fetch_node)
    builder.add_node("analysis", analysis_node)
    builder.add_node("report", report_node)
    builder.add_edge(START, "supervisor")
    builder.add_edge("data_fetch", "supervisor")
    builder.add_edge("analysis", "supervisor")
    builder.add_edge("report", "supervisor")
    builder.add_edge("supervisor",END)
    return builder.compile()

# 执行工作流示例
if __name__ == "__main__":
    graph = compile_workflow()
    img_bytes = graph.get_graph(xray=True).draw_mermaid_png()
    img = PILImage.open(BytesIO(img_bytes))
    plt.imshow(img)
    plt.axis('off')
    plt.show()
    init_state = SupervisorState(
        stock_symbol = 'AAPL',
        messages=[HumanMessage(content="请给出 AAPL 股票的投资建议")]
    )
    result = graph.invoke(init_state.model_dump())
    print("工作流执行完成")
    print(f"股票代码: {result.get('stock_symbol')}")
    print(f"数据获取状态: {'成功' if result.get('fetch_data') else '失败'}")
    print(f"分析状态: {'成功' if result.get('analysis') else '失败'}")
    print(f"报告状态: {'成功' if result.get('report') else '失败'}")
    if result.get('error'):
        print(f"错误信息: {result.get('error')}")
    if result.get('report'):
        print("报告内容预览:")
        report_preview = str(result.get('report'))
        print(f"{report_preview}...")