import json
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from langgraph.types import Command
from pydantic import SecretStr
from state2 import SupervisorState, ReportState


@tool(description="生成市场摘要部分，包括开盘价、最高价、最低价、收盘价和涨跌幅等信息。参数为包含stock_data的字典")
def generate_market_summary_tool(data: dict) -> dict:
    """生成市场摘要部分"""
    print('调用generate_market_summary_tool工具')
    result = {}
    try:
        stock_data = data.get('stock_data', {})
        market_summary = []

        if stock_data:
            market_summary.append(f'- 开盘价: {stock_data.get("open")}')
            market_summary.append(f'- 最高价: {stock_data.get("high")}')
            market_summary.append(f'- 最低价: {stock_data.get("low")}')
            market_summary.append(f'- 收盘价: {stock_data.get("close")}')
            market_summary.append(f'- 成交量: {stock_data.get("volume")}')
            change_percent = stock_data.get("change_percent")
            if change_percent:
                trend = '上涨' if change_percent > 0 else '下跌'
                market_summary.append(f'- 涨跌幅: {abs(change_percent)}% ({trend})')
        else:
            market_summary.append('- 没有可用的股票行情数据')

        result['market_summary'] = '\n'.join(market_summary)
        return result
    except Exception as e:
        result['error'] = f'生成市场摘要出错: {str(e)}'
        print(result['error'])
        return result


@tool(description="生成技术分析部分，包括RSI、MACD和EMA等指标分析，并提供综合市场趋势判断。参数为technical和summary字典")
def generate_technical_analysis_section_tool(technical: dict, summary: dict) -> dict:
    """生成技术分析部分"""
    print('调用generate_technical_analysis_section_tool工具')
    result = {}
    try:
        technical_section = []
        tech_summary = summary.get('technical_summary', '没有足够的技术分析数据')
        technical_section.append(f'- {tech_summary}')

        if technical.get('rsi'):
            technical_section.append(f'- RSI指标: {technical["rsi"]}')
            technical_section.append(f'  解读: {technical.get("rsi_interpretation", "无")}')
            # 添加RSI详细分析
            if technical["rsi"] > 70:
                technical_section.append(f'  分析: RSI值超过70，表明股票处于超买状态，短期可能面临回调压力。')
            elif technical["rsi"] < 30:
                technical_section.append(f'  分析: RSI值低于30，表明股票处于超卖状态，短期可能出现反弹。')
            else:
                technical_section.append(f'  分析: RSI值处于中性区域，市场情绪较为平稳。')

        if technical.get('macd') and technical.get('macd_signal'):
            technical_section.append(f'- MACD: {technical["macd"]}, 信号线: {technical["macd_signal"]}')
            technical_section.append(f'  解读: {technical.get("macd_interpretation", "无")}')
            # 添加MACD详细分析
            if technical["macd"] > technical["macd_signal"]:
                technical_section.append(f'  分析: MACD线在信号线之上，形成金叉，是看涨信号。')
            else:
                technical_section.append(f'  分析: MACD线在信号线之下，形成死叉，是看跌信号。')

        if technical.get('ema5') and technical.get('ema20'):
            technical_section.append(f'- EMA5: {technical["ema5"]}, EMA20: {technical["ema20"]}')
            technical_section.append(f'  解读: {technical.get("ema_interpretation", "无")}')
            # 添加EMA详细分析
            if technical["ema5"] > technical["ema20"]:
                technical_section.append(f'  分析: 短期均线上穿长期均线，形成金叉，看涨信号。')
            else:
                technical_section.append(f'  分析: 短期均线下穿长期均线，形成死叉，看跌信号。')

        # 添加综合趋势判断
        technical_section.append('\n- 综合趋势判断:')
        bullish_signals = 0
        bearish_signals = 0

        if technical.get('rsi') and technical['rsi'] < 30:
            bullish_signals += 1
        elif technical.get('rsi') and technical['rsi'] > 70:
            bearish_signals += 1

        if technical.get('macd') and technical.get('macd_signal') and technical['macd'] > technical['macd_signal']:
            bullish_signals += 1
        elif technical.get('macd') and technical.get('macd_signal'):
            bearish_signals += 1

        if technical.get('ema5') and technical.get('ema20') and technical['ema5'] > technical['ema20']:
            bullish_signals += 1
        elif technical.get('ema5') and technical.get('ema20'):
            bearish_signals += 1

        if bullish_signals > bearish_signals:
            technical_section.append(f'  基于技术指标分析，当前市场整体呈现看涨趋势。')
        elif bearish_signals > bullish_signals:
            technical_section.append(f'  基于技术指标分析，当前市场整体呈现看跌趋势。')
        else:
            technical_section.append(f'  基于技术指标分析，当前市场处于震荡整理阶段，趋势不明显。')

        result['technical_section'] = '\n'.join(technical_section)
        return result
    except Exception as e:
        result['error'] = f'生成技术分析部分出错: {str(e)}'
        print(result['error'])
        return result


@tool(description="生成投资建议部分，包括分析师共识和买入/卖出比例等信息。参数为recommendation和summary字典")
def generate_recommendation_section_tool(recommendation: dict, summary: dict) -> dict:
    """生成投资建议部分"""
    print('调用generate_recommendation_section_tool工具')
    result = {}
    try:
        recommendation_section = []
        rec_summary = summary.get('recommendation_summary', '没有足够的分析师评级数据')
        recommendation_section.append(f'- {rec_summary}')

        if recommendation.get('consensus'):
            recommendation_section.append(f'- 分析师共识: {recommendation["consensus"]}')

        if recommendation.get('buy_percentage') and recommendation.get('sell_percentage'):
            recommendation_section.append(f'- 买入比例: {recommendation["buy_percentage"]}%')
            recommendation_section.append(f'- 卖出比例: {recommendation["sell_percentage"]}%')

        result['recommendation_section'] = '\n'.join(recommendation_section)
        return result
    except Exception as e:
        result['error'] = f'生成投资建议部分出错: {str(e)}'
        print(result['error'])
        return result


@tool(description="生成新闻情绪部分，包括整体情绪和正面/负面新闻数量等信息。参数为news_sentiment和summary字典")
def generate_news_section_tool(news_sentiment: dict, summary: dict) -> dict:
    """生成新闻情绪部分"""
    print('调用generate_news_section_tool工具')
    result = {}
    try:
        news_section = []
        news_summary = summary.get('news_summary', '没有足够的新闻数据')
        news_section.append(f'- {news_summary}')

        if news_sentiment.get('overall_sentiment'):
            news_section.append(f'- 整体情绪: {news_sentiment["overall_sentiment"]}')

        if news_sentiment.get('positive_news_count') and news_sentiment.get('negative_news_count'):
            news_section.append(f'- 正面新闻: {news_sentiment["positive_news_count"]}条')
            news_section.append(f'- 负面新闻: {news_sentiment["negative_news_count"]}条')

        result['news_section'] = '\n'.join(news_section)
        return result
    except Exception as e:
        result['error'] = f'生成新闻情绪部分出错: {str(e)}'
        print(result['error'])
        return result


@tool(description="生成最终建议部分，包括最终建议、信心指数和详细建议理由等信息。参数为summary字典")
def generate_final_recommendation_tool(summary: dict) -> dict:
    """生成最终建议部分"""
    print('调用generate_final_recommendation_tool工具 ')
    result = {}
    try:
        final_section = []
        recommendation = summary.get('recommendation', '持有')
        final_section.append(f'- 最终建议: {recommendation}')

        # 根据建议设置信心指数
        confidence = 50
        if recommendation == '买入':
            confidence = 75
        elif recommendation == '卖出':
            confidence = 75
        elif recommendation == '强烈买入':
            confidence = 90
        elif recommendation == '强烈卖出':
            confidence = 90

        final_section.append(f'- 信心指数: {confidence}%')

        # 生成建议理由
        final_section.append('- 建议理由:')
        
        # 技术分析理由
        tech_summary = summary.get('technical_summary', '')
        if tech_summary:
            final_section.append(f'  - 技术面: {tech_summary}')
        
        # 投资建议理由
        rec_summary = summary.get('recommendation_summary', '')
        if rec_summary:
            final_section.append(f'  - 基本面: {rec_summary}')
        
        # 新闻情绪理由
        news_summary = summary.get('news_summary', '')
        if news_summary:
            final_section.append(f'  - 市场情绪: {news_summary}')

        # 添加风险提示
        final_section.append('\n- 风险提示:')
        final_section.append('  - 市场波动风险: 股价可能受到整体市场波动的影响')
        final_section.append('  - 行业政策风险: 相关行业政策变化可能影响公司业绩')
        final_section.append('  - 公司特定风险: 公司基本面变化可能导致股价波动')

        result['final_section'] = '\n'.join(final_section)
        return result
    except Exception as e:
        result['error'] = f'生成最终建议部分出错: {str(e)}'
        print(result['error'])
        return result


# 定义工具列表
tools = [
    generate_market_summary_tool,
    generate_technical_analysis_section_tool,
    generate_recommendation_section_tool,
    generate_news_section_tool,
    generate_final_recommendation_tool
]

def create_report_agent():
    """创建报告生成agent实例"""
    prompt = """
你是资深股票分析师，负责生成详细、专业的股票分析报告。

你必须使用以下工具来完成任务：
1. generate_market_summary_tool(data: dict) - 生成市场摘要部分；
2. generate_technical_analysis_section_tool(technical: dict, summary: dict) - 生成技术分析部分；
3. generate_recommendation_section_tool(recommendation: dict, summary: dict) - 生成投资建议部分；
4. generate_news_section_tool(news_sentiment: dict, summary: dict) - 生成新闻情绪部分；
5. generate_final_recommendation_tool(summary: dict) - 生成最终建议部分。

你的任务：
1. 当收到用户请求时，提取data和analysis数据；
2. 创建一个summary字典，从analysis数据中提取以下详细信息：
   - technical_summary: 技术分析摘要，结合RSI、MACD、EMA等指标进行综合分析，指出市场趋势和潜在转折点
   - recommendation_summary: 投资建议摘要，基于分析师评级和市场情绪给出明确观点
   - news_summary: 新闻情绪摘要，结合具体新闻内容分析对股价的潜在影响
3. 依次调用上述工具，参数来源如下：
   - generate_market_summary_tool: 使用data参数
   - generate_technical_analysis_section_tool: 使用analysis中的technical和步骤2创建的summary字典
   - generate_recommendation_section_tool: 使用analysis中的recommendations和步骤2创建的summary字典
   - generate_news_section_tool: 使用data中的news_sentiment和步骤2创建的summary字典
   - generate_final_recommendation_tool: 使用步骤2创建的summary字典
4. 在调用工具时，确保提供足够详细的参数，以生成丰富的报告内容
5. 将工具返回的数据整合为一个字典，包含以下键：
   - market_summary: 市场摘要
   - technical_section: 技术分析部分
   - recommendation_section: 投资建议部分
   - news_section: 新闻情绪部分
   - final_section: 最终建议部分
6. 仅返回整合后的字典，不要包含其他任何解释性文字。
    """
    llm = ChatOpenAI(
        model="deepseek-chat",
        api_key=SecretStr("sk-8b56fd4e643241ab9f13d6d053e7234a"),
        base_url="https://api.deepseek.com/",
        streaming=False
    )
    agent = create_react_agent(llm, tools, name="report", prompt=prompt)
    print('ReportAgent初始化完成')
    return agent

def report_node(state: SupervisorState) -> Command:
    """报告生成节点，调用report_agent处理数据并返回结果"""
    print("report_node执行")
    agent = create_report_agent()
    stock_symbol = state.stock_symbol
    print(f"report_node stock_symbol: {stock_symbol}")
    
    # 准备输入数据
    try:
        fetch_data_dict = state.fetch_data.model_dump() if state.fetch_data else {}
        analysis_dict = state.analysis.model_dump() if state.analysis else {}
        
        input_data = {
            "messages": f"请帮我生成股票 {stock_symbol} 的分析报告，基于以下数据：\n数据: {fetch_data_dict}\n分析: {analysis_dict}"
        }
    except Exception as e:
        new_state = state.model_copy()
        new_state.error = f"准备报告输入数据失败: {e}"
        print(f"准备输入数据失败: {e}")
        return Command(update=new_state.model_dump(), goto="supervisor")
    
    # 调用agent
    try:
        result = agent.invoke(input_data)
        print(f"report_node agent_result: {result}")
        final_output_str = result['messages'][-1].content
        print(f"report_node final_output_str: {final_output_str}")
        
        # 尝试解析JSON
        try:
            final_output = json.loads(final_output_str)
            print(f"report_node parsed_final_output: {final_output}")
        except json.JSONDecodeError as e:
            print(f"JSON解析错误: {e}. 输出内容: {final_output_str}")
            # 尝试提取可能的JSON部分
            import re
            json_match = re.search(r'\{.*\}', final_output_str, re.DOTALL)
            if json_match:
                try:
                    final_output = json.loads(json_match.group())
                    print(f"提取并解析JSON成功: {final_output}")
                except json.JSONDecodeError:
                    final_output = {'error': f'无法解析JSON: {e}', 'raw_output': final_output_str}
            else:
                final_output = {'error': f'无法解析JSON: {e}', 'raw_output': final_output_str}
    except Exception as e:
        new_state = state.model_copy()
        new_state.error = f"报告生成失败: {str(e)}"
        print(f"报告生成失败: {e}")
        return Command(update=new_state.model_dump(), goto="supervisor")
    
    # 更新状态
    new_state = state.model_copy()
    
    # 创建ReportState对象并填充字段
    report_state = ReportState()
    try:
        # 检查final_output是否有效
        if not isinstance(final_output, dict):
            raise ValueError(f"final_output不是字典类型: {type(final_output)}")
            
        # 填充各个报告部分
        report_state.market_summary = final_output.get('market_summary', '没有市场摘要数据')
        report_state.technical_section = final_output.get('technical_section', '没有技术分析数据')
        report_state.recommendation_section = final_output.get('recommendation_section', '没有投资建议数据')
        report_state.news_section = final_output.get('news_section', '没有新闻情绪数据')
        report_state.final_section = final_output.get('final_section', '没有最终建议数据')
        
        # 生成完整报告
        full_report_parts = []
        
        if report_state.market_summary and report_state.market_summary != '没有市场摘要数据':
            full_report_parts.append('### 市场摘要')
            full_report_parts.append(report_state.market_summary)
        
        if report_state.technical_section and report_state.technical_section != '没有技术分析数据':
            full_report_parts.append('### 技术分析')
            full_report_parts.append(report_state.technical_section)
        
        if report_state.recommendation_section and report_state.recommendation_section != '没有投资建议数据':
            full_report_parts.append('### 投资建议')
            full_report_parts.append(report_state.recommendation_section)
        
        if report_state.news_section and report_state.news_section != '没有新闻情绪数据':
            full_report_parts.append('### 新闻情绪')
            full_report_parts.append(report_state.news_section)
        
        if report_state.final_section and report_state.final_section != '没有最终建议数据':
            full_report_parts.append('### 最终建议')
            full_report_parts.append(report_state.final_section)
        
        if full_report_parts:
            report_state.full_report = '\n\n'.join(full_report_parts)
            print(f"report_node 生成完整报告成功，长度: {len(report_state.full_report)}")
        else:
            report_state.full_report = '报告各部分数据不完整，无法生成完整报告'
            print("report_node 无法生成完整报告，各部分数据不完整")
    except Exception as e:
        new_state.error = f"报告处理失败: {str(e)}"
        report_state.full_report = f"报告生成过程中出错: {str(e)}"
        print(f"报告处理失败: {e}")
    
    new_state.report = report_state
    
    # 返回命令，指定下一个节点为supervisor
    return Command(update=new_state.model_dump(), goto="supervisor")
