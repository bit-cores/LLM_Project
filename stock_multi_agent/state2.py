from typing import Optional, List, Annotated
from langchain_core.messages import BaseMessage
from langgraph.graph import MessagesState

from pydantic import BaseModel, Field

class DataFetchState(BaseModel):
    stock_data: Optional[dict] = None # 行情数据
    analyst_recommendations: Optional[dict] = None # 分析师推荐
    news_sentiment: Optional[dict] = None  #公司敏感新闻

class AnalysisState(BaseModel):
    technical: Optional[dict] = None
    recommendations: Optional[dict] = None
    sentiment: Optional[dict] = None


class ReportState(BaseModel):
    market_summary: Optional[str] = None
    technical_section: Optional[str] = None
    recommendation_section: Optional[str] = None
    news_section: Optional[str] = None
    final_section: Optional[str] = None
    full_report: Optional[str] = None


class SupervisorState(BaseModel):
    stock_symbol: Optional[str] = None
    fetch_data: DataFetchState = Field(default_factory=DataFetchState)
    analysis: AnalysisState = Field(default_factory=AnalysisState)
    report: ReportState = Field(default_factory=ReportState)
    error: Optional[str] = None
    next_agent: Optional[str] = None
    messages: List[BaseMessage]
