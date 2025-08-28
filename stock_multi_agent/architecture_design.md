# 股票分析多Agent系统架构设计文档

## 1. 系统概述
本系统是一个基于LangGraph的多Agent股票分析系统，通过协调多个专业化Agent完成股票数据获取、分析和报告生成的全流程。系统采用模块化设计，各Agent负责特定功能，通过明确的接口和状态管理机制实现协同工作。

## 2. 架构设计

### 2.1 整体架构
系统采用分层架构，主要包含以下几层：
- **接口层**：提供用户交互和外部系统集成的接口
- **协调层**：由Supervisor Agent负责，管理工作流和Agent调度
- **功能层**：包含Data Fetch、Analysis和Report三个专业化Agent
- **数据层**：定义和管理系统状态与数据模型

### 2.2 组件关系图
```
+----------------+    +----------------+    +----------------+
|                |    |                |    |                |
|  Data Fetch    |    |   Analysis     |    |    Report      |
|    Agent       |    |    Agent       |    |    Agent       |
|                |    |                |    |                |
+-------+--------+    +-------+--------+    +-------+--------+
        |                      |                      |
        +----------------------+----------------------+
                              |
                      +-------v--------+
                      |                |
                      |  Supervisor    |
                      |     Agent      |
                      |                |
                      +-------+--------+
                              |
                      +-------v--------+
                      |                |
                      |  Agent         |
                      |  Interface     |
                      |                |
                      +-------+--------+
                              |
                      +-------v--------+
                      |                |
                      |     UI         |
                      |                |
                      +----------------+
```

## 3. 核心组件详细设计

### 3.1 Supervisor Agent
- **职责**：协调工作流，根据系统状态决定下一步执行的Agent
- **实现方式**：基于提示词的LLM决策
- **关键文件**：supervisor.py
- **核心逻辑**：
  ```python
def supervisor_node(state: SupervisorState) -> Command:
    # 检查错误状态
    if state.error:
        return Command(update={"error": state.error}, goto="__end__")
    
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
    
    # 返回调度命令
    next_agent = response.get("next_agent", "END")
    if next_agent == "END" or next_agent == "__end__":
        return Command(goto=END)
    
    return Command(goto=next_agent)
  ```

### 3.2 Data Fetch Agent
- **职责**：获取股票行情数据、分析师评级和新闻情绪数据
- **实现方式**：调用外部API和数据处理逻辑
- **关键文件**：data_fetch_agent.py
- **输入/输出**：
  - 输入：股票代码
  - 输出：股票数据、分析师推荐、新闻情绪

### 3.3 Analysis Agent
- **职责**：对获取的数据进行技术分析和情绪分析
- **实现方式**：基于规则和模型的分析算法
- **关键文件**：analysis_agent.py
- **输入/输出**：
  - 输入：股票数据、分析师推荐、新闻情绪
  - 输出：技术分析结果、投资建议、情绪分析结果

### 3.4 Report Agent
- **职责**：基于分析结果撰写最终投资报告
- **实现方式**：模板驱动的报告生成
- **关键文件**：report_agent.py
- **输入/输出**：
  - 输入：技术分析结果、投资建议、情绪分析结果
  - 输出：完整的投资报告

## 4. 状态管理设计
系统使用Pydantic模型定义和管理状态，确保数据一致性和类型安全。

### 4.1 核心状态模型
```python
# 数据获取状态
class DataFetchState(BaseModel):
    stock_data: Optional[dict] = None  # 行情数据
    analyst_recommendations: Optional[dict] = None  # 分析师推荐
    news_sentiment: Optional[dict] = None  # 公司敏感新闻

# 分析状态
class AnalysisState(BaseModel):
    technical: Optional[dict] = None
    recommendations: Optional[dict] = None
    sentiment: Optional[dict] = None

# 报告状态
class ReportState(BaseModel):
    market_summary: Optional[str] = None
    technical_section: Optional[str] = None
    recommendation_section: Optional[str] = None
    news_section: Optional[str] = None
    final_section: Optional[str] = None
    full_report: Optional[str] = None

# 总状态
class SupervisorState(BaseModel):
    stock_symbol: Optional[str] = None
    fetch_data: DataFetchState = Field(default_factory=DataFetchState)
    analysis: AnalysisState = Field(default_factory=AnalysisState)
    report: ReportState = Field(default_factory=ReportState)
    error: Optional[str] = None
    next_agent: Optional[str] = None
    messages: List[BaseMessage]
```

### 4.2 状态流转
- 初始状态：各子状态为空
- 数据获取后：更新fetch_data状态
- 分析完成后：更新analysis状态
- 报告生成后：更新report状态
- 出错时：更新error状态

## 5. 工作流设计
使用LangGraph构建工作流，定义Agent之间的交互逻辑。

### 5.1 工作流定义
```python
def compile_workflow():
    builder = StateGraph(SupervisorState)
    builder.add_node("supervisor", supervisor_node)
    builder.add_node("data_fetch", data_fetch_node)
    builder.add_node("analysis", analysis_node)
    builder.add_node("report", report_node)
    builder.add_edge(START, "supervisor")
    builder.add_edge("data_fetch", "supervisor")
    builder.add_edge("analysis", "supervisor")
    builder.add_edge("report", "supervisor")
    builder.add_edge("supervisor", END)
    return builder.compile()
```

### 5.2 执行流程
1. 启动工作流，初始状态传入Supervisor
2. Supervisor根据当前状态决定下一个执行的Agent
3. 执行选定的Agent，更新系统状态
4. 返回Supervisor，重复步骤2-3直到任务完成或出错
5. 工作流结束，返回最终状态

## 6. 接口设计
AgentInterface类提供了系统与外部交互的接口。

```python
class AgentInterface:
    def __init__(self):
        self.graph = compile_workflow()
        self.current_state: Optional[SupervisorState] = None
        
    async def run_agent(self, stock_code: str) -> Dict[str, Any]:
        # 初始化状态并运行工作流
        initial_state = SupervisorState(...)
        final_state = await self.graph.ainvoke(initial_state)
        
        # 提取结果
        result = {
            "stock_code": stock_code,
            "stock_data": final_state.get('fetch_data', {}).get('stock_data'),
            "analysis_result": { ... },
            "report": final_state.get('report'),
            "error": final_state.get('error')
        }
        return result
```

## 7. 错误处理机制
- **层级错误处理**：各Agent内部实现错误处理
- **全局错误监控**：Supervisor检查error状态并在必要时终止工作流
- **异常捕获**：AgentInterface中使用try-except捕获执行过程中的异常

## 8. 技术选型
- **框架**：LangGraph、LangChain
- **模型**：DeepSeek Chat
- **数据模型**：Pydantic
- **UI**：Streamlit
- **语言**：Python

## 9. 扩展性设计
- **模块化架构**：各Agent独立实现，易于替换和扩展
- **状态隔离**：不同类型的状态独立管理，便于添加新状态
- **工作流可配置**：通过修改supervisor_prompt和工作流定义，可以轻松调整系统行为

## 10. 部署考虑
- **依赖管理**：使用requirements.txt管理依赖
- **配置管理**：敏感信息如API密钥通过环境变量或配置文件管理
- **异步支持**：系统支持异步执行，提高并发处理能力

---
文档版本：v1.0
创建日期：2023-XX-XX
更新日期：2023-XX-XX