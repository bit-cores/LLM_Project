from typing import Dict, Optional, Any
from supervisor import compile_workflow
from state2 import SupervisorState, DataFetchState, AnalysisState, ReportState
from langchain_core.messages import HumanMessage
import asyncio

class AgentInterface:
    def __init__(self):
        self.graph = compile_workflow()
        self.current_state: Optional[SupervisorState] = None
        
    async def run_agent(self, stock_code: str) -> Dict[str, Any]:
        """运行agent流程并返回结果"""
        initial_state = SupervisorState(
            stock_symbol=stock_code,
            fetch_data=DataFetchState(),
            analysis=AnalysisState(),
            report=ReportState(),
            messages=[HumanMessage(content=f"请分析{stock_code}股票")],
            error=None,
            next_agent=None
        )
        
        try:
            # 运行图并获取最终状态
            final_state = await self.graph.ainvoke(initial_state)
            self.current_state = final_state
            
            # 提取有用的结果
            result = {
                "stock_code": stock_code,
                "stock_data": final_state.get('fetch_data', {}).get('stock_data'),
                "analysis_result": {
                    "technical": final_state.get('analysis', {}).get('technical'),
                    "recommendations": final_state.get('analysis', {}).get('recommendations'),
                    "sentiment": final_state.get('analysis', {}).get('sentiment')
                },
                "report": final_state.get('report'),
                "error": final_state.get('error')
            }
            return result
        except Exception as e:
            return {
                "stock_code": stock_code,
                "error": f"运行出错: {str(e)}"
            }

    def get_current_state(self) -> Optional[SupervisorState]:
        """获取当前状态"""
        return self.current_state

    def clear_state(self) -> None:
        """清除当前状态"""
        self.current_state = None

# 创建接口实例供UI使用
agent_interface = AgentInterface()