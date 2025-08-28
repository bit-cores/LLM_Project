## Langchain React Agent

### Agent基础架构
![agent_Architecture.png](react_agent/images/agent_Architecture.png)


### React机制
![react.png](react_agent/images/react.png)


### React agent执行流程
![react_agent_process.png](react_agent/images/react_agent_process.png)


## Langchain Plan‑and‑Execute Agent
    Langchain实现的具有自主规划能力的Agent

### 架构原理：Planner + Executor 分工协作
![Architecture.png](Plan%E2%80%91and%E2%80%91Execute_agent/images/Architecture.png)
Plan‑and‑Execute 架构引入两个核心组件
- 规划器（Planner）：
负责将复杂任务分解为有序的子任务序列，类似项目经理的角色。
输入：用户原始任务、工具列表
输出：结构化步骤计划（如["查询天气","推荐景点","规划行程"]）
- 执行器（Executor）：
负责按计划执行每个子任务，本质是一个 ReAct 风格的 Agent。
输入：单个子任务、工具集
输出：子任务执行结果
协作流程：
1. 用户提交复杂任务
2. Planner 生成详细步骤计划
3. Executor 按顺序执行每个步骤
4. 返回最终整合结果

###  整体流程
![Process.png](Plan%E2%80%91and%E2%80%91Execute_agent/images/Process.png)



## Langgraph 简历筛选 Agent
### 目标任务：
从简历和岗位描述中自动筛选候选人
在自动化招聘系统中，简历筛选是第一步。我们希望构建一个子图，完成以下流程：
读取岗位描述和候选人简历 → 提取技能 → 对齐岗位要求 → 打分评分 → 输出筛选结论

### 业务场景拆解
我们的业务目标是：自动化完成候选人简历的初筛。典型流程可拆分为三大阶段：
1. 输入初始化
  - 从外部载入岗位描述（JD）与简历文本(Resume)。
2. 核心筛选流程
  - 技能提取：调用 LLM 从 JD 与简历中抽取结构化技能信息。
  - 技能评分：基于提取出的技能，按预设规则计算总分与优势/劣势列表。
  - 决策生成：综合评分与技能优势/劣势，给出「通过/待定/不通过」的判断。
3. 输出
  - 最终结果写回状态并打印或存储。
  - 
### 工作流的图示
![graph.png](resume_agent/images/graph.png)


## Langgraph 股票奥分析 多Agent
### 效果图
![ui.png](stock_multi_agent/images/ui.png)

### 工作流图示
![graph.png](stock_multi_agent/images/graph.png)

### 架构设计
我们将构建一个基于 LangGraph 的多 Agent 股票分析系统，并通过 Streamlit 提供交互界面。系统分为四个主要层级，架构图如下：
![Architecture.png](stock_multi_agent/images/Architecture.png)
- UI 层：使用 Streamlit 构建用户界面，负责输入/展示分析结果；
- 接口层：封装一个统一接口，负责触发 LangGraph 流程、管理运行状态；
- 协调层（Supervisor Agent）：调度中心，负责按流程控制各个子 Agent 的执行顺序；
- 执行层（子 Agent）：包括 Data Fetch、Analysis 和 Report 三个专业化 Agent，分别负责抓取数据、分析信息、生成报告。
Supervisor 是这个系统的“大脑”，它会在每个阶段检查状态，判断哪个子 Agent 该被执行，并根据结果跳转到下一个节点。

## RAG 与检索系统

### 效果图
![ui.png](rag/images/ui.png)

### 架构设计
![Architecture.png](rag/images/Architecture.png)

### 技术栈选型
3.1 核心组件说明
![component.png](rag/images/component.png)


## MCP Server集成和创建![img.png](img.png)

### 集成效果图
![claude.png](mcp/images/claude.png)
![claude2.png](mcp/images/claude2.png)

### 时序图
![process.png](mcp/images/process.png)

### MCP Inspector调试
![img.png](mcp/images/inspector.png)


## Prompt Engineering 
![img.png](prompt%20enginering/images/img.png)