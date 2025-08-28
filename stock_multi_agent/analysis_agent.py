import pandas as pd
import json
import numpy as np
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from pydantic import SecretStr
from ta.momentum import RSIIndicator
from ta.trend import MACD, EMAIndicator
from langgraph.prebuilt import create_react_agent
from langgraph.types import Command
from state2 import SupervisorState


@tool(description="对股票数据进行技术分析, 包括RSI, MACD和EMA指标计算")
def technical_analysis_tool(data: dict) -> dict:
    """对股票数据进行技术分析, 包括RSI, MACD和EMA指标计算"""
    print("start technical_analysis_tool")
    result = {}

    try:
        # 获取收盘价
        close_price = data.get('close')
        if close_price:
            # 假设我们有过去14天的收盘价（这里用随机数据模拟）
            np.random.seed(42)
            past_prices = np.random.normal(close_price, 5, 14)  # 生成14个接近当前价格的随机数
            past_prices = np.append(past_prices, close_price)  # 添加当前价格
            past_prices = sorted(past_prices)  # 排序以便模拟时间序列

            # 计算RSI
            rsi_indicator = RSIIndicator(pd.Series(past_prices), window=14)
            rsi = rsi_indicator.rsi().iloc[-1]
            result['rsi'] = round(rsi, 2)

            # RSI解读
            if rsi < 30:
                result['rsi_interpretation'] = '超卖，可能反弹'
            elif rsi > 70:
                result['rsi_interpretation'] = '超买，可能回调'
            else:
                result['rsi_interpretation'] = '中性'

            # 计算MACD
            macd_indicator = MACD(pd.Series(past_prices))
            macd = macd_indicator.macd().iloc[-1]
            signal = macd_indicator.macd_signal().iloc[-1]
            result['macd'] = round(macd, 4)
            result['macd_signal'] = round(signal, 4)

            # MACD解读
            if macd > signal:
                result['macd_interpretation'] = 'MACD金叉，看涨'
            else:
                result['macd_interpretation'] = 'MACD死叉，看跌'

            # 计算5日均线和20日均线
            ema5_indicator = EMAIndicator(pd.Series(past_prices), window=5)
            ema20_indicator = EMAIndicator(pd.Series(past_prices), window=20)
            ema5 = ema5_indicator.ema_indicator().iloc[-1]
            ema20 = ema20_indicator.ema_indicator().iloc[-1]
            result['ema5'] = round(ema5, 2)
            result['ema20'] = round(ema20, 2)

            # 均线解读
            if ema5 > ema20:
                result['ema_interpretation'] = '短期均线上穿长期均线，形成金叉，看涨'
            else:
                result['ema_interpretation'] = '短期均线下穿长期均线，形成死叉，看跌'

        return result
    except Exception as e:
        print(f'技术分析工具执行失败: {str(e)}')
        result['error'] = f'技术分析工具执行失败: {str(e)}'
        return result

@tool(description="对分析师评级数据进行分析")
def recommendation_analysis_tool(data: dict) -> dict:
    """对分析师评级数据进行分析"""
    print("start recommendation_analysis_tool")
    result = {}

    try:
        # 提取评级数据
        strong_buy = data.get('strong_buy', 0)
        buy = data.get('buy', 0)
        hold = data.get('hold', 0)
        sell = data.get('sell', 0)
        strong_sell = data.get('strong_sell', 0)
        period = data.get('period')

        result['strong_buy'] = strong_buy
        result['buy'] = buy
        result['hold'] = hold
        result['sell'] = sell
        result['strong_sell'] = strong_sell
        result['period'] = period

        # 计算总评级数和买入/卖出比例
        total = strong_buy + buy + hold + sell + strong_sell
        if total > 0:
            result['buy_percentage'] = round((strong_buy + buy) / total * 100, 2)
            result['sell_percentage'] = round((sell + strong_sell) / total * 100, 2)
            result['hold_percentage'] = round(hold / total * 100, 2)

            # 分析师共识
            if result['buy_percentage'] > 60:
                result['consensus'] = '强烈买入'
            elif result['buy_percentage'] > 30:
                result['consensus'] = '买入'
            elif result['sell_percentage'] > 60:
                result['consensus'] = '强烈卖出'
            elif result['sell_percentage'] > 30:
                result['consensus'] = '卖出'
            else:
                result['consensus'] = '持有'
        else:
            result['consensus'] = '无共识'

        return result
    except Exception as e:
        print(f'分析师评级分析工具执行失败: {str(e)}')
        result['error'] = f'分析师评级分析工具执行失败: {str(e)}'
        return result

@tool(description="对新闻进行情绪分析")
def news_sentiment_analysis_tool(data: dict) -> dict:
    """对新闻进行情绪分析"""
    print("start news_sentiment_analysis_tool")
    result = {}

    try:
        result['news_count'] = len(data.get('recent_news', []))
        result['recent_news'] = data.get('recent_news', [])[:3]

        # 获取新闻情绪数据
        result['positive_news_count'] = data.get('positive_news_count', 0)
        result['negative_news_count'] = data.get('negative_news_count', 0)
        result['neutral_news_count'] = data.get('neutral_news_count', 0)
        result['overall_sentiment'] = data.get('overall_sentiment', '中性')

        return result
    except Exception as e:
        print(f'新闻情绪分析工具执行失败: {str(e)}')
        result['error'] = f'新闻情绪分析工具执行失败: {str(e)}'
        return result

# 定义工具列表
tools = [
    technical_analysis_tool,
    recommendation_analysis_tool,
    news_sentiment_analysis_tool
]


def create_analysis_agent():
    """创建分析agent实例"""
    prompt = """
你是分析专家，负责对股票数据进行全面分析。

你必须使用以下工具来完成任务：
1. technical_analysis_tool(data: dict) - 对股票数据进行技术分析；
2. recommendation_analysis_tool(data: dict) - 对分析师评级数据进行分析；
3. news_sentiment_analysis_tool(data: dict) - 对新闻进行情绪分析。

你的任务：
1. 当收到用户请求时，提取其中的数据；
2. 依次调用上述三个工具，参数为提取的数据；
3. 将三个工具返回的结果整合为一个字典，包含以下键：
   - technical: 技术分析结果
   - recommendations: 分析师评级分析结果
   - sentiment: 新闻情绪分析结果
4. 仅返回整合后的字典，不要包含其他任何解释性文字。
    """

    llm = ChatOpenAI(
        model="deepseek-chat",
        api_key=SecretStr("sk-8b56fd4e643241ab9f13d6d053e7234a"),
        base_url="https://api.deepseek.com/",
        streaming=False
    )
    return create_react_agent(
        model=llm,
        tools=tools,
        name="analysis",
        prompt=prompt
    )

def analysis_node(state: SupervisorState) -> Command:
    """分析节点，调用analysis_agent处理数据并返回结果"""
    print("analysis_node执行")
    agent = create_analysis_agent()

    try:
        input_data = state.fetch_data.model_dump()
        result = agent.invoke({"messages": f"请帮我分析以下股票数据: {json.dumps(input_data)}"})
        final_output_str = result['messages'][-1].content
        print("analysis_node final_output_str", final_output_str)
        final_output = json.loads(final_output_str)
    except Exception as e:
        new_state = state.model_copy()
        new_state.error = f"数据分析失败: {e}"
        return Command(update=new_state.model_dump(), goto="supervisor")
    
    # 更新状态
    new_state = state.model_copy()
    if "technical" in final_output:
        new_state.analysis.technical = final_output["technical"]
    if "recommendations" in final_output:
        new_state.analysis.recommendations = final_output["recommendations"]
    if "sentiment" in final_output:
        new_state.analysis.sentiment = final_output["sentiment"]

    # 返回命令，指定下一个节点为supervisor
    return Command(update=new_state.model_dump(), goto="supervisor")
