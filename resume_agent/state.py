from typing import TypedDict, Dict, Any, List


class ResumeScreeningState(TypedDict):
    jd: str  # 岗位描述文本
    resume: str  # 候选人简历文本
    skills: Dict[str, Any]  # 提取出来的技能信息，通常为键→值结构
    score: Dict[str, Any]  # 技能评分结果，包含 total_score、strengths、weaknesses
    decision: str  # 最终筛选决策，"通过"、"待定" 或 "不通过"
    total_score: int  # 总分，范围 0–100
    strengths: List[str]  # 优势
    weaknesses: List[str]  # 劣势