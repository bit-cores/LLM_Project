from typing import Dict, Any

from langchain_core.messages import HumanMessage

from supervisor import compile_workflow
from state2 import SupervisorState


def main(stock_symbol: str = 'TSLA') -> Dict[str, Any]:
    """主函数，启动supervisor多agent系统

    Args:
        stock_symbol (str): 要分析的股票代码，默认为'AAPL'

    Returns:
        Dict[str, Any]: 包含分析结果的字典
    """
    print(f'启动股票 {stock_symbol} 分析')

    try:
        # 编译工作流
        print('编译supervisor工作流')
        graph = compile_workflow()
        print('工作流编译完成')

        # 设置初始状态
        initial_state = SupervisorState(
            stock_symbol=stock_symbol,
            messages=[
                HumanMessage(content=f"请分析股票 {stock_symbol} 并生成完整报告。")
            ]
        )
        print(f'初始状态: {initial_state}')

        print('开始运行supervisor工作流')
        result = graph.invoke(initial_state)
        print(f'工作流执行结果: {result}')

        # 检查是否有错误
        if result.get('error'):
            error_msg = f'工作流执行出错: {result["error"]}'
            print(error_msg)
            return {'success': False, 'error': error_msg}

        # 打印报告
        if result.get('report'):
            print(f'股票 {stock_symbol} 分析报告生成成功')
            print('\n' + '='*50)
            print(f'股票 {stock_symbol} 市场分析报告')
            print('='*50)
            print(result['report'])
            print('='*50)
            return {'success': True, 'report': result['report']}
        else:
            error_msg = f'股票 {stock_symbol} 分析报告生成失败'
            print(error_msg)
            # 打印结果中的所有字段，以便调试
            print(f'结果中的其他字段: {[k for k in result.keys() if k != "report"]}')
            return {'success': False, 'error': error_msg}
    except Exception as e:
        error_msg = f'分析过程中发生错误: {str(e)}'
        print(error_msg)
        # 打印异常的详细信息
        import traceback
        traceback.print_exc()
        return {'success': False, 'error': error_msg}


if __name__ == '__main__':
    # 可以在这里指定股票代码，默认为'TSLA'
    main()