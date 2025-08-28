import streamlit as st
import asyncio
import pandas as pd
from agent_interface import agent_interface

# 设置页面配置
st.set_page_config(
    page_title="股票分析Agent",
    page_icon="📈",
    layout="wide"
)

# 页面标题和描述
st.title("📈 股票分析Agent")
st.markdown("输入股票代码，获取详细的市场分析和报告")

# 侧边栏 - 输入区域
with st.sidebar:
    st.header("输入参数")
    stock_code = st.text_input("股票代码", value="AAPL", help="输入要分析的股票代码，例如AAPL、MSFT等")
    run_button = st.button("运行分析", type="primary")

# 主内容区域
if run_button:
    with st.spinner("正在分析数据..."):
        try:
            # 使用asyncio.run运行异步任务
            result = asyncio.run(agent_interface.run_agent(stock_code))
            
            # 检查是否有错误
            if result.get("error"):
                st.error(f"错误: {result['error']}")
            else:
                # 显示股票基本信息
                st.subheader(f"股票代码: {result['stock_code']}")
                
                # 显示股票数据
                if result['stock_data']:
                    st.write("### 股票数据")
                    stock_df = pd.DataFrame([result['stock_data']])
                    st.dataframe(stock_df, use_container_width=True)
                else:
                    st.info("未获取到股票数据")
                
                # 显示分析结果
                if result['analysis_result']:
                    st.write("### 分析结果")
                    
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.write("#### 技术分析")
                        if result['analysis_result']['technical']:
                            # 确保技术分析数据保持为字符串类型
                            technical_data = result['analysis_result']['technical']
                            technical_df = pd.DataFrame.from_dict(
                                technical_data, orient='index', columns=['值']
                            )
                            # 显式设置'值'列为字符串类型
                            technical_df['值'] = technical_df['值'].astype(str)
                            st.dataframe(technical_df, use_container_width=True)
                        else:
                            st.info("无技术分析数据")
                    
                    with col2:
                        st.write("#### 分析师推荐")
                        if result['analysis_result']['recommendations']:
                            st.write(result['analysis_result']['recommendations'])
                        else:
                            st.info("无分析师推荐数据")
                    
                    with col3:
                        st.write("#### 市场情绪")
                        if result['analysis_result']['sentiment']:
                            st.write(result['analysis_result']['sentiment'])
                        else:
                            st.info("无市场情绪数据")
                else:
                    st.info("未获取到分析结果")
                
                # 显示报告
                report_has_valid_full_report = False
                if 'report' in result and result['report']:
                    if isinstance(result['report'], dict):
                        report_has_valid_full_report = ('full_report' in result['report'] and 
                                                      result['report']['full_report'] and 
                                                      result['report']['full_report'] not in ['没有生成完整报告', '报告各部分数据不完整，无法生成完整报告'])
                    else:
                        report_has_valid_full_report = (hasattr(result['report'], 'full_report') and 
                                                      result['report'].full_report and 
                                                      result['report'].full_report not in ['没有生成完整报告', '报告各部分数据不完整，无法生成完整报告'])
                
                if report_has_valid_full_report:
                    st.write("### 分析报告")
                    if isinstance(result['report'], dict):
                        st.markdown(result['report']['full_report'])
                    else:
                        st.markdown(result['report'].full_report)
                else:
                    st.info("未生成分析报告")
        except Exception as e:
            st.error(f"运行出错: {str(e)}")
else:
    st.info("请在侧边栏输入股票代码并点击'运行分析'按钮")

# 页脚
st.markdown("---")
st.markdown("股票分析Agent © 2023")