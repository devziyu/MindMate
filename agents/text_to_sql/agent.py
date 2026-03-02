"""
Text to SQL Agent
Text to SQL 智能体：将自然语言转换为 SQL 查询并执行
"""
import logging
from typing import Any, Dict, List, Optional
from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType
from agents.text_to_sql.types import TextToSQLState, DecisionType, ValidationResult, VisualizationType
from agents.text_to_sql.nodes.query_rewrite import QueryRewriteNode
from agents.text_to_sql.nodes.memory_retrieval import MemoryRetrievalNode
from agents.text_to_sql.nodes.decision import DecisionNode
from agents.text_to_sql.nodes.sql_generator import SQLGeneratorNode
from agents.text_to_sql.nodes.critic import CriticNode
from agents.text_to_sql.nodes.validator import SQLValidatorNode
from agents.text_to_sql.nodes.executor import SQLExecutorNode
from agents.text_to_sql.nodes.visualization import VisualizationNode
from agents.text_to_sql.nodes.memory_writer import MemoryWriterNode

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from config.settings import settings

logger = logging.getLogger(__name__)


class TextToSQLAgent(BaseAgent):
    """
    Text to SQL 智能体

    工作流：
    1. Query Rewrite: 重写用户查询
    2. Memory RAG: 检索相似的历史 SQL
    3. Decision: 决定是使用现有 SQL、调整 SQL 还是生成新 SQL
    4. SQL Generator: 生成/调整 SQL
    5. Critic: 高级审查
    6. Validator: 静态验证
    7. Executor: 执行 SQL (需要用户确认)
    8. Visualization: 可视化结果
    9. Memory Writer: 存储 NL + SQL
    """

    def __init__(
        self,
        agent_id: str = "text_to_sql",
        llm: Optional[ChatOpenAI] = None,
        embeddings: Optional[OpenAIEmbeddings] = None,
        mock_mode: bool = False,
        memory_store: Optional[List] = None,
        mysql_config: Optional[Dict] = None
    ):
        super().__init__(
            agent_id=agent_id,
            name="Text to SQL Agent",
            description="将自然语言查询转换为 SQL 并执行",
            agent_type=AgentType.CUSTOM
        )

        # 初始化 LLM 和 Embeddings
        self.llm = llm or ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            temperature=0.2
        )

        self.embeddings = embeddings or OpenAIEmbeddings(
            model=settings.embedding_model,
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url
        )

        # 共享的记忆存储
        self.memory_store = memory_store or []

        # 初始化各个节点
        self.query_rewriter = QueryRewriteNode(self.llm)
        self.memory_retrieval = MemoryRetrievalNode(self.llm, self.embeddings, self.memory_store)
        self.decision_maker = DecisionNode(self.llm)
        self.sql_generator = SQLGeneratorNode(self.llm)
        self.critic = CriticNode(self.llm)
        self.validator = SQLValidatorNode(allow_write_operations=False)
        self.executor = SQLExecutorNode(mock_mode=mock_mode, mysql_config=mysql_config)
        self.visualizer = VisualizationNode()
        self.memory_writer = MemoryWriterNode(self.memory_store)

    def build_graph(self) -> StateGraph:
        """构建 LangGraph 工作流"""
        graph = StateGraph(TextToSQLState)

        # 添加节点
        graph.add_node("query_rewrite", self._rewrite_node)
        graph.add_node("memory_retrieval", self._memory_retrieval_node)
        graph.add_node("decision", self._decision_node)
        graph.add_node("sql_generator", self._sql_generator_node)
        graph.add_node("critic", self._critic_node)
        graph.add_node("validator", self._validator_node)
        graph.add_node("executor", self._executor_node)
        graph.add_node("visualization", self._visualization_node)
        graph.add_node("memory_writer", self._memory_writer_node)
        graph.add_node("error_handler", self._error_handler_node)

        # 设置入口点
        graph.set_entry_point("query_rewrite")

        # 添加边
        graph.add_edge("query_rewrite", "memory_retrieval")
        graph.add_edge("memory_retrieval", "decision")
        graph.add_edge("decision", "sql_generator")
        graph.add_edge("sql_generator", "critic")
        graph.add_edge("critic", "validator")
        graph.add_conditional_edges(
            "validator",
            self._check_validation,
            {
                "valid": "executor",
                "retry": "sql_generator",
                "error": "error_handler"
            }
        )
        graph.add_conditional_edges(
            "executor",
            self._check_execution,
            {
                "success": "visualization",
                "waiting": END,  # 等待用户确认
                "error": "error_handler"
            }
        )
        graph.add_edge("visualization", "memory_writer")
        graph.add_edge("memory_writer", END)
        graph.add_edge("error_handler", END)

        return graph.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        """获取初始状态"""
        return {
            "user_query": "",
            "database": None,  # 目标数据库名
            "database_schema": None,
            "connection_params": None,
            "rewritten_query": None,
            "similar_sqls": [],
            "decision": None,
            "selected_sql": None,
            "generated_sql": None,
            "adjusted_sql": None,
            "final_sql": None,
            "validation_result": None,
            "validation_errors": [],
            "execution_result": None,
            "execution_error": None,
            "row_count": 0,
            "visualization_type": VisualizationType.TABLE,
            "visualization_data": None,
            "user_confirmed": False,
            "error": None,
            "iterations": 0,
            "metadata": {}
        }

    # 节点实现

    async def _rewrite_node(self, state: TextToSQLState) -> TextToSQLState:
        """查询重写节点"""
        return await self.query_rewriter.rewrite(state)

    async def _memory_retrieval_node(self, state: TextToSQLState) -> TextToSQLState:
        """记忆检索节点"""
        return await self.memory_retrieval.retrieve(state)

    async def _decision_node(self, state: TextToSQLState) -> TextToSQLState:
        """决策节点"""
        return await self.decision_maker.decide(state)

    async def _sql_generator_node(self, state: TextToSQLState) -> TextToSQLState:
        """SQL 生成节点"""
        return await self.sql_generator.generate(state)

    async def _critic_node(self, state: TextToSQLState) -> TextToSQLState:
        """审查节点"""
        return await self.critic.review(state)

    async def _validator_node(self, state: TextToSQLState) -> TextToSQLState:
        """验证节点"""
        return await self.validator.validate(state)

    async def _executor_node(self, state: TextToSQLState) -> TextToSQLState:
        """执行节点"""
        return await self.executor.execute(state)

    async def _visualization_node(self, state: TextToSQLState) -> TextToSQLState:
        """可视化节点"""
        return await self.visualizer.visualize(state)

    async def _memory_writer_node(self, state: TextToSQLState) -> TextToSQLState:
        """记忆写入节点"""
        return await self.memory_writer.write(state)

    async def _error_handler_node(self, state: TextToSQLState) -> TextToSQLState:
        """错误处理节点"""
        error = state.get("error", "未知错误")
        validation_errors = state.get("validation_errors", [])

        if validation_errors:
            state["execution_result"] = {
                "error": error,
                "validation_errors": validation_errors
            }
        else:
            state["execution_result"] = {"error": error}

        return state

    # 条件边函数

    def _check_validation(self, state: TextToSQLState) -> str:
        """检查验证结果"""
        validation_result = state.get("validation_result")

        if validation_result == ValidationResult.VALID:
            return "valid"
        elif validation_result == ValidationResult.WARNING:
            return "valid"  # 警告也可以继续
        else:
            # 检查迭代次数，避免无限循环
            if state.get("iterations", 0) > 3:
                return "error"
            return "retry"

    def _check_execution(self, state: TextToSQLState) -> str:
        """检查执行结果"""
        if not state.get("user_confirmed", False):
            return "waiting"

        if state.get("execution_error"):
            return "error"

        return "success"

    # 公共方法

    def confirm_execution(self) -> None:
        """确认执行 SQL（供外部调用）"""
        if self._current_state:
            self._current_state["user_confirmed"] = True

    def get_generated_sql(self) -> Optional[str]:
        """获取生成的 SQL（用于用户确认前查看）"""
        if self._current_state:
            return self._current_state.get("final_sql")
        return None

    def get_visualization(self) -> Optional[Dict]:
        """获取可视化结果"""
        if self._current_state:
            return self._current_state.get("visualization_data")
        return None

    def load_memory(self, memory_data: List[Dict]) -> None:
        """加载历史记忆"""
        self.memory_writer.load_memory(memory_data)
        # 更新记忆检索器的记忆存储
        self.memory_retrieval.memory_store = self.memory_store

    def export_memory(self) -> List[Dict]:
        """导出历史记忆"""
        return self.memory_writer.export_memory()

    def get_memory_stats(self) -> Dict[str, Any]:
        """获取记忆统计"""
        return self.memory_writer.get_stats()

    async def test_connection(self, database: Optional[str] = None) -> Dict[str, Any]:
        """
        测试 MySQL 连接

        Args:
            database: 数据库名，可选

        Returns:
            测试结果
        """
        return await self.executor.test_connection(database)

    async def get_databases(self) -> List[str]:
        """
        获取所有数据库列表

        Returns:
            数据库名列表
        """
        return await self.executor.get_databases()

    async def get_tables(self, database: str) -> List[Dict[str, str]]:
        """
        获取数据库中的所有表

        Args:
            database: 数据库名

        Returns:
            表信息列表
        """
        return await self.executor.get_tables(database)

    async def get_table_schema(self, database: str, table_name: str) -> List[Dict[str, Any]]:
        """
        获取表结构

        Args:
            database: 数据库名
            table_name: 表名

        Returns:
            列信息列表
        """
        return await self.executor.get_table_schema(database, table_name)
