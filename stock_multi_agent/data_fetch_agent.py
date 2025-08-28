import json
import finnhub
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from langgraph.types import Command
from pydantic import SecretStr
from datetime import datetime, timedelta
from state2 import SupervisorState

FINNHUB_API_KEY = 'd2619t1r01qhge4eu7igd2619t1r01qhge4eu7j0'
client = finnhub.Client(api_key=FINNHUB_API_KEY)


@tool(description="获取股票行情数据。参数为symbol，例如 'AAPL'")
def fetch_stock_quote(symbol: str) -> dict:
    """获取股票行情数据"""
    print(f"start fetch_stock_quote for {symbol}")
    try:
        quote = client.quote(symbol)
        if not quote or "c" not in quote:
            raise RuntimeError("行情数据不完整")
        datat = {
            "open": quote["o"], "high": quote["h"], "low": quote["l"],
            "close": quote["c"], "previous_close": quote["pc"],
            "change": quote["d"], "change_percent": quote["dp"],
        }
        return datat
    except Exception as e:
        raise RuntimeError(f"fetch_stock_quote 失败: {e}")


@tool(description="获取分析师推荐数据。参数为symbol，例如 'AAPL'")
def fetch_analyst_recommendations(symbol: str) -> dict:
    """获取分析师推荐数据"""
    print(f"fetch_analyst_recommendations for {symbol}")
    try:
        recs = client.recommendation_trends(symbol) or []
        if not recs:
            raise ValueError("空的 recommendation_trends 数据")

        latest = recs[-1]
        total = sum(latest.get(k, 0)
                    for k in ["strongBuy", "buy", "hold", "sell", "strongSell"]) or 1

        return {
            "strong_buy": latest.get("strongBuy", 0),
            "buy": latest.get("buy", 0),
            "hold": latest.get("hold", 0),
            "sell": latest.get("sell", 0),
            "strong_sell": latest.get("strongSell", 0),
            "consensus": latest.get("consensus", ""),
            "period": latest.get("period", ""),
            "buy_percentage": round((latest.get("strongBuy", 0)
                                 + latest.get("buy", 0)) / total * 100, 2),
            "sell_percentage": round((latest.get("sell", 0)
                                  + latest.get("strongSell", 0)) / total * 100, 2),
        }
    except Exception as e:
        raise RuntimeError(f"fetch_analyst_recommendations 失败: {e}")

@tool(description="获取公司最近一周新闻及情绪分析。参数为symbol，例如 'AAPL'")
def fetch_news_sentiment(symbol: str) -> dict:
    """获取公司最近一周新闻及情绪分析"""
    print(f"fetch_news_sentiment for {symbol}")
    try:

        today = datetime.now().strftime("%Y-%m-%d")
        week_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        news_list = client.company_news(symbol, _from=week_ago, to=today) or []

        pos = neg = neu = 0
        recent = []
        pos_kws = ["positive", "growth", "up", "success", "profit", "gain", "win", "strong", "excellent", "outperform"]
        neg_kws = ["negative", "loss", "down", "fail", "decline", "weak", "poor", "underperform", "risk", "trouble"]

        for item in news_list[:5]:
            headline = (item.get("headline") or "").lower()
            if any(k in headline for k in pos_kws):
                pos += 1
            elif any(k in headline for k in neg_kws):
                neg += 1
            else:
                neu += 1

            recent.append({
                "headline": item.get("headline", ""),
                "summary": item.get("summary", ""),
                "datetime": item.get("datetime", 0),
                "url": item.get("url", "")
            })

        total = pos + neg + neu
        overall = (
            "无数据" if total == 0
            else "正面" if pos > neg * 1.5
            else "负面" if neg > pos * 1.5
            else "中性"
        )
        return {
            "positive_news_count": pos,
            "negative_news_count": neg,
            "neutral_news_count": neu,
            "overall_sentiment": overall,
            "recent_news": recent
        }
    except Exception as e:
        raise RuntimeError(f"fetch_news_sentiment 失败: {e}")



# 定义工具列表
tools = [
    fetch_stock_quote,
    fetch_analyst_recommendations,
    fetch_news_sentiment
]


def create_data_fetch_agent():
    """创建数据获取agent实例"""
    prompt = """
你是数据获取专家，负责获取股票相关数据。

你必须使用以下工具来完成任务：
1. fetch_stock_quote(symbol: str) - 获取指定股票的行情数据；
2. fetch_analyst_recommendations(symbol: str) - 获取分析师评级数据；
3. fetch_news_sentiment(symbol: str) - 获取新闻情绪数据。

你的任务：
1. 当收到用户请求时，提取股票代码；
2. 依次调用上述三个工具，参数为提取的股票代码；
3. 将三个工具返回的数据整合为一个字典，包含以下键：
   - stock_data: 股票行情数据
   - analyst_recommendations: 分析师评级数据
   - news_sentiment: 新闻情绪数据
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
        name="data_fetch",
        prompt=prompt
    )

def data_fetch_node(state: SupervisorState) -> Command:
    """数据获取节点，调用data_fetch_agent处理数据并返回结果"""
    print("data_fetch_node执行")
    agent = create_data_fetch_agent()
    stock_symbol =state.stock_symbol
    print("data_fetch_node stock_symbol:",stock_symbol)
    
    # 调用agent
    try:
        result = agent.invoke({"messages": f"请帮我获取股票 {stock_symbol} 的行情、分析师建议和新闻情绪"})
        final_output_str = result['messages'][-1].content
        print("data_fetch_node final_output_str", final_output_str)
        final_output = json.loads(final_output_str)
    except Exception as e:
        new_state = state.copy()
        new_state.error = f"数据获取失败: {e}"
        return Command(update=new_state.dict(), goto="supervisor")
    
    # 更新状态
    new_state = state.copy()
    if "stock_data" in final_output:
        new_state.fetch_data.stock_data = final_output["stock_data"]
    if "analyst_recommendations" in final_output:
        new_state.fetch_data.analyst_recommendations = final_output["analyst_recommendations"]
    if "news_sentiment" in final_output:
        new_state.fetch_data.news_sentiment = final_output["news_sentiment"]
    
    # 返回命令，指定下一个节点为supervisor
    return Command(update=new_state.dict(), goto="supervisor")

