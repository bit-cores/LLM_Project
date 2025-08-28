import pathlib
import sqlite3

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.constants import END
from langgraph.graph import StateGraph, START
from PIL import Image as PILImage
import matplotlib.pyplot as plt
from io import BytesIO

from sub_graph.resume_subgraph import build_resume_screening_subgraph
from sub_graph.state import ResumeScreeningState


# 构建主图
def build_main_graph():
    # 创建 SQLite 连接
    conn = sqlite3.connect("resume_memory.db", check_same_thread=False)
    memory = SqliteSaver(conn)

    graph = StateGraph(ResumeScreeningState)
    graph.add_node("init_inputs", init_inputs)
    graph.add_node("resume_subgraph", build_resume_screening_subgraph())  # 将子图作为单节点
    graph.add_edge(START, "init_inputs")
    graph.add_edge("init_inputs", "resume_subgraph")
    graph.add_edge("resume_subgraph", END)
    return graph.compile(checkpointer=memory)

# 加载文件
def load_file(path: str) -> str:
    return pathlib.Path(path).read_text(encoding="utf-8")


def init_inputs(state: ResumeScreeningState) -> ResumeScreeningState:
    state["jd"] = load_file("jd.md")
    state["resume"] = load_file("resume.md")
    return state


# if __name__ == "__main__":
#     main_graph = build_main_graph()
#     config: RunnableConfig = {"configurable": {"thread_id": "resume_001"}}
#     result = main_graph.invoke({}, config)
#     print("=== 简历筛选结果 ===")
#     print(f"决策结果：{result['decision']}")
#     print(f"总分：{result['total_score']}")
#     print("优势：")
#     for s in result['strengths']:
#         print(f"- {s}")
#     print("劣势：")
#     for w in result['weaknesses']:
#         print(f"- {w}")

    # 显示图
    # img_bytes = main_graph.get_graph(xray=True).draw_mermaid_png()
    # img = PILImage.open(BytesIO(img_bytes))
    # plt.imshow(img)
    # plt.axis('off')
    # plt.show()

if __name__ == "__main__":
    main_graph = build_main_graph()
    config: RunnableConfig = {"configurable": {"thread_id": "resume_001"}}

    print("=== 节点执行中间结果 ===")
    final_state = None
    for chunk in main_graph.stream({}, config, stream_mode="updates"):
        # 每次 chunk 是一个 dict，key 为节点名，value 为该节点更新的 state
        for node_name, update in chunk.items():
            print(f"[{node_name}] 执行完成，输出：")
            print(update)
            print("-" * 40)
            final_state = update  # 最后一个节点的更新

    # 如果你还想输出最终整体决策结果，可从 final_state 或 graph.get_state() 中获取
    if final_state is not None:
        print("\n=== 简历筛选最终结果 ===")
        # 假设最终 state 包含 decision、total_score、strengths、weaknesses
        print(f"决策结果：{final_state.get('decision')}")
        print(f"总分：{final_state.get('total_score')}")
        print("优势：")
        for s in final_state.get('strengths', []):
            print(f"- {s}")
        print("劣势：")
        for w in final_state.get('weaknesses', []):
            print(f"- {w}")


