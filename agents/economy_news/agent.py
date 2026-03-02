"""
经济新闻智能体

基于 LangGraph 的经济新闻抓取、分析和报告生成智能体。
继承自 Core Agent Framework 的 BaseAgent。
"""
from typing import Dict, Any
from datetime import datetime
from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType, workflow_node
from agents.economy_news.types import EconomyNewsState
from agents.economy_news.nodes import (
    fetch_economy_news_node,
    should_fetch_more,
    analyze_all_news_node,
    generate_summary_node,
    generate_html_report_node,
    save_report_node
)
from config.settings import settings


class EconomyNewsAgent(BaseAgent):
    """
    经济新闻智能体
    
    功能：
    - 抓取央视经济新闻
    - 使用 LLM 分析新闻内容
    - 生成 HTML 报告
    """

    def __init__(
        self,
        agent_id: str = "economy_news",
        name: str = "经济新闻智能体",
        description: str = "抓取、分析经济新闻并生成报告"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.NEWS_ANALYZER
        )
        self._default_page_count = settings.default_page_count

    def build_graph(self) -> StateGraph:
        """
        构建经济新闻智能体的 LangGraph 工作流
        
        工作流流程：
        fetch_news -> (should_fetch_more) -> fetch_news / analyze_news
        analyze_news -> generate_summary -> generate_report -> save_report -> END
        """
        workflow = StateGraph(EconomyNewsState)

        # 添加节点
        workflow.add_node("fetch_news", fetch_economy_news_node)
        workflow.add_node("analyze_news", analyze_all_news_node)
        workflow.add_node("generate_summary", generate_summary_node)
        workflow.add_node("generate_report", generate_html_report_node)
        workflow.add_node("save_report", save_report_node)

        # 设置入口点
        workflow.set_entry_point("fetch_news")

        # 添加条件边：判断是否继续抓取
        workflow.add_conditional_edges(
            "fetch_news",
            should_fetch_more,
            {
                "continue": "fetch_news",
                "done": "analyze_news"
            }
        )

        # 添加普通边
        workflow.add_edge("analyze_news", "generate_summary")
        workflow.add_edge("generate_summary", "generate_report")
        workflow.add_edge("generate_report", "save_report")
        workflow.add_edge("save_report", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        """获取初始状态"""
        return {
            # 配置参数
            "page_count": self._default_page_count,
            "output_path": str(settings.ensure_output_dir()),

            # 原始数据
            "raw_news": [],

            # 处理状态
            "current_page": 1,
            "fetch_error": None,

            # 分析结果
            "analyses": [],
            "report_data": None,

            # 输出
            "html_output": None,
            "output_file": None,

            # 元数据
            "start_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "end_time": None,
            "status": "running"
        }

    async def run(
        self,
        page_count: int = None,
        output_path: str = None
    ) -> Dict[str, Any]:
        """
        运行经济新闻智能体
        
        Args:
            page_count: 抓取页数
            output_path: 输出路径
        
        Returns:
            最终状态
        """
        # 更新配置
        if page_count is not None:
            self._default_page_count = page_count

        # 准备输入
        input_data = {
            "page_count": page_count or self._default_page_count,
            "output_path": output_path or str(settings.ensure_output_dir())
        }

        print("=" * 50)
        print(f"{self.name}")
        print("=" * 50)
        print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"抓取页数: {input_data['page_count']}")
        print("-" * 50)

        # 执行工作流
        try:
            final_state = await self.execute(input_data)

            print("-" * 50)
            print(f"结束时间: {final_state.get('end_time', 'N/A')}")
            print(f"状态: {final_state.get('status', 'unknown')}")

            if final_state.get("status") == "success":
                print(f"输出文件: {final_state.get('output_file', 'N/A')}")
                print("\n处理完成！")
            else:
                error = final_state.get("fetch_error", "未知错误")
                print(f"\n处理失败: {error}")

            return final_state

        except Exception as e:
            print(f"\n运行出错: {str(e)}")
            return {
                **self.get_initial_state(),
                "status": "error",
                "fetch_error": str(e)
            }
