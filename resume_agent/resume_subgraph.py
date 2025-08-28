import pathlib

from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from langchain.chains import LLMChain
from langgraph.constants import END, START
from langgraph.graph import StateGraph
from pydantic import SecretStr

from sub_graph.state import ResumeScreeningState

# 初始化 LLM
llm = ChatOpenAI(
    model="deepseek-chat",
    api_key=SecretStr("sk-8b56fd4e643241ab9f13d6d053e7234a"),
    base_url="https://api.deepseek.com/",
    temperature=0.2,
)

# 输出解析器
json_parser = JsonOutputParser()

# --- 技能提取  ---
extract_prompt = PromptTemplate.from_template(
    template="""
你是一位AI招聘专家，请阅读以下岗位描述与简历内容，并提取应聘者的核心技能，输出纯 JSON 格式，不要添加任何额外说明文字。

岗位描述：
{jd}

简历内容：
{resume}

输出格式示例：
{format_instructions}
""",
    partial_variables={"format_instructions": json_parser.get_format_instructions()}
)
extract_chain = extract_prompt | llm | json_parser


def extract_skills(state: ResumeScreeningState) -> ResumeScreeningState:
    parsed = extract_chain.invoke({
        "jd": state["jd"],
        "resume": state["resume"]
    })
    state["skills"] = parsed
    return state


# --- 技能评分  ---
score_prompt = PromptTemplate.from_template(
    template="""
你是 AI 招聘专家，请根据以下技能信息，为候选人的简历进行评分，返回纯 JSON 并且不要任何多余文字。

技能数据：
{skills}

评分规则：
- 总分为 100 分
- 请在 JSON 中返回：
  - total_score: 0~100 的整数
  - strengths: 在哪些维度表现优秀的列表
  - weaknesses: 在哪些维度表现不足的列表

{format_instructions}
""",
    partial_variables={"format_instructions": json_parser.get_format_instructions()}
)
score_chain = score_prompt | llm | json_parser


def calculate_score(state: ResumeScreeningState) -> ResumeScreeningState:
    parsed = score_chain.invoke({
        "skills": state["skills"]
    })
    state["score"] = parsed
    return state


# --- 决策 Agent ---
decision_prompt = PromptTemplate.from_template(
    template="""
你是资深 AI 招聘专家，请根据候选人的评分结果与技能优势劣势，给出是否通过初筛的判断，并输出精炼的总结。

输入如下：
评分信息：
{score}

技能结构化信息：
{skills}

请返回如下 JSON 格式（仅返回 JSON）：
- total_score: 整数分数
- strengths: 精选2-3条优势，总结清晰
- weaknesses: 精选1-2条明显劣势

{format_instructions}
""",
    partial_variables={"format_instructions": json_parser.get_format_instructions()}
)
decision_chain = decision_prompt | llm | json_parser


def make_decision(state: ResumeScreeningState) -> ResumeScreeningState:
    parsed = decision_chain.invoke({
        "score": state["score"],
        "skills": state["skills"]
    })
    total_score = state.get("score", {}).get("total_score", 0)
    if total_score >= 70:
        decision = "通过"
    elif total_score >= 60:
        decision = "待定"
    else:
        decision = "不通过"
    state["decision"] = decision
    state["total_score"] = total_score
    state["strengths"] = parsed.get("strengths", [])
    state["weaknesses"] = parsed.get("weaknesses", [])
    return state


# --- 子图构建 ---
def build_resume_screening_subgraph():
    workflow = StateGraph(ResumeScreeningState)
    workflow.add_node("extract_skills", extract_skills)
    workflow.add_node("calculate_score", calculate_score)
    workflow.add_node("make_decision", make_decision)
    workflow.add_edge(START, "extract_skills")
    workflow.add_edge("extract_skills", "calculate_score")
    workflow.add_edge("calculate_score", "make_decision")
    workflow.add_edge("make_decision", END)
    return workflow.compile()

