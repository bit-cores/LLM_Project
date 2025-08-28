import urllib.parse
from langchain.tools import tool
from langchain_openai import ChatOpenAI
from langchain_experimental.plan_and_execute import PlanAndExecute, load_chat_planner, load_agent_executor
import requests
from datetime import datetime, timedelta
from pydantic import SecretStr

AMAP_API_KEY = "49d2bec49dcc9223962e261a0c3340e9"  # 高德地图开放平台API Key


@tool(description="根据行程日期查询天气，参数为中文城市名、行程起始日期(YYYY-MM-DD)和行程天数（1-7天）")
def get_weather(city: str, start_date: str, days: int = 3) -> str:
    """使用高德地图API查询未来1-7天天气"""
    # 参数验证
    if days < 1 or days > 7:
        return "参数错误：行程天数必须为1-7天（高德天气API限制）"

    try:
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
    except ValueError:
        return "参数错误：日期格式必须为YYYY-MM-DD（如2025-07-09）"

    # 计算结束日期
    end_dt = start_dt + timedelta(days=days - 1)
    end_date = end_dt.strftime("%Y-%m-%d")

    # 高德天气API请求
    params = {
        "key": AMAP_API_KEY,
        "city": city,
        "extensions": "all",  # 返回详细天气信息
        "output": "json"
    }

    try:
        response = requests.get(
            "https://restapi.amap.com/v3/weather/weatherInfo",
            params=params,
            timeout=10
        )
        response.raise_for_status()
        data = response.json()

        if data["status"] != "1":
            return f"天气查询失败：{data.get('info', '未知错误')}"

        # 解析天气数据（只取未来days天）
        forecasts = data["forecasts"][0]["casts"]
        if len(forecasts) < days:
            return f"警告：仅获取到{len(forecasts)}天天气数据（可能超过API支持范围）"

        # 格式化输出
        result = f"{city} {start_date}至{end_date}（{days}天）天气情况：\n"
        for i in range(days):
            forecast = forecasts[i]
            date_str = (start_dt + timedelta(days=i)).strftime("%Y-%m-%d")
            result += f"{i + 1}. {date_str}：{forecast['dayweather']}，气温{forecast['nighttemp']}-{forecast['daytemp']}℃，{forecast['daywind']}{forecast['daypower']}级\n"

        # 添加行程建议
        result += "\n行程建议：\n"
        for i in range(days):
            forecast = forecasts[i]
            date_str = (start_dt + timedelta(days=i)).strftime("%Y-%m-%d")
            if "雨" in forecast["dayweather"]:
                result += f"- {date_str}有雨，建议携带雨具或安排室内活动\n"
            if int(forecast["daytemp"]) > 35:
                result += f"- {date_str}高温，建议避免正午户外活动\n"

        return result

    except Exception as e:
        return f"API调用错误：{str(e)}"


# 景点推荐工具
@tool(description="根据城市和兴趣类型推荐景点，参数为中文城市名（如三亚、北京）和兴趣类型（如亲子、历史、自然）")
def recommend_attractions(city: str, interest: str) -> str:
    """使用高德地图API推荐景点"""
    # 高德POI类型编码映射（部分）
    interest_mapping = {
        "亲子": "110000|090000",  # 风景名胜+娱乐场所
        "历史": "100000",  # 文物古迹
        "自然": "110000"  # 风景名胜
    }

    # 转换兴趣类型为POI编码
    poi_types = interest_mapping.get(interest, "110000")

    # API请求参数
    params = {
        "key": AMAP_API_KEY,
        "keywords": interest,
        "types": poi_types,
        "city": city,
        "citylimit": "true",  # 严格限定城市
        "offset": 10,  # 返回10个结果
        "page": 1,
        "output": "json"
    }

    try:
        response = requests.get(
            "https://restapi.amap.com/v3/place/text",
            params=params,
            timeout=10
        )
        response.raise_for_status()
        data = response.json()

        if data["status"] != "1":
            return f"景点推荐失败：{data.get('info', '未知错误')}"

        if int(data["count"]) == 0:
            return f"未找到{city}{interest}相关景点"

        # 解析结果
        attractions = []
        for poi in data["pois"]:
            attractions.append({
                "name": poi["name"],
                "address": poi["address"],
                "rating": poi.get("biz_ext", {}).get("rating", "暂无评分"),
                "type": poi["type"]
            })

        # 格式化输出
        result = f"{city}{interest}景点推荐：\n"
        for i, attr in enumerate(attractions, 1):
            result += f"{i}. {attr['name']}\n   地址：{attr['address']}\n   评分：{attr['rating']}\n   类型：{attr['type']}\n"

        return result

    except Exception as e:
        return f"API调用错误：{str(e)}"


@tool(
    description="根据城市、日期和预算查询酒店，参数为中文城市名、入住日期(YYYY-MM-DD)、离店日期(YYYY-MM-DD)和预算等级(经济型/舒适型/豪华型)")
def recommend_hotels(city: str, checkin_date: str, checkout_date: str, budget: str) -> str:
    """查询酒店并生成有效预订链接"""
    # 1. 预算映射
    budget_mapping = {
        "经济型": "0,500",
        "舒适型": "501,1500",
        "豪华型": "1501,5000"
    }
    if budget not in budget_mapping:
        return "预算等级错误：仅支持经济型/舒适型/豪华型"

    # 2. 高德POI搜索
    params = {
        "key": AMAP_API_KEY,
        "keywords": "酒店",
        "city": city,
        "citylimit": "true",
        "offset": 5,
        "extensions": "all"
    }

    try:
        response = requests.get(
            "https://restapi.amap.com/v3/place/text",
            params=params,
            timeout=10
        )
        data = response.json()

        if data["status"] != "1":
            return f"查询失败：{data.get('info', '未知错误')}"

        # 3. 生成美团搜索链接（修复核心）
        output = f"{city} {checkin_date}-{checkout_date} {budget}酒店推荐：\n"
        for i, poi in enumerate(data["pois"][:5], 1):
            # 编码酒店名称
            encoded_name = urllib.parse.quote(poi["name"])
            # 构造搜索链接（包含日期参数）
            booking_url = (
                f"https://hotel.meituan.com/search/{city}?"
                f"keyword={encoded_name}&"
                f"checkin={checkin_date}&"
                f"checkout={checkout_date}"
            )

            output += (
                f"{i}. {poi['name']}\n"
                f"   地址：{poi['address']}\n"
                f"   评分：{poi.get('biz_ext', {}).get('rating', '暂无')}/5.0\n"
                f"   预订链接：{booking_url}\n"
            )
        return output + "\n提示：点击链接跳转至美团搜索结果页，选择对应酒店即可预订"

    except Exception as e:
            return f"查询错误：{str(e)}"


tools = [get_weather, recommend_attractions, recommend_hotels]

# Planner的LLM
reason_llm = ChatOpenAI(
    model="deepseek-reasoner",  # 使用deepseek-r1推理模型
    api_key=SecretStr("sk-8b56fd4e643241ab9f13d6d053e7234a"),
    base_url="https://api.deepseek.com/",
    streaming=True
)

# Executor的LLM
executor_llm = ChatOpenAI(
    model="deepseek-chat",
    api_key=SecretStr("sk-8b56fd4e643241ab9f13d6d053e7234a"),
    base_url="https://api.deepseek.com/",
    streaming=True
)

# 创建规划器和执行器
planner = load_chat_planner(executor_llm)
executor = load_agent_executor(executor_llm, tools, verbose=True)

# 创建Plan-and-Execute Agent
agent = PlanAndExecute(
    planner=planner,
    executor=executor,
    verbose=True
)


# 系统提示词
def get_system_prompt() -> str:
    today = datetime.today()
    date_str = today.strftime("%Y年%m月%d日（%A）")
    year = today.strftime("%Y")

    return f"""
    当前真实时间是{date_str}，所有日期计算必须基于这个基准时间。
    特别注意：
    1. 当用户提到相对日期（如“7月13日”、“下周一”、“明天”）时，默认年份为{year}年
    2. 查询天气/酒店等工具时必须使用完整的{year}年日期，不能省略年份
    3. 如遇模糊时间，请主动补全为{year}年的标准格式（如：{year}-07-13）
    """


if __name__ == "__main__":
    # 复杂旅行规划任务
    task = get_system_prompt() + """
    请帮我规划三亚3天亲子游，入住时间为 7月17日。
    1. 请考虑天气情况安排户外活动。
    2. 推荐适合5岁儿童的景点。
    3. 推荐豪华型酒店。
    4. 每天行程不超过3个主要活动，避免太赶。
    """

    # 执行任务
    final_result = agent.run(task)
    print("\n===== 最终行程规划 =====")
    print(final_result)