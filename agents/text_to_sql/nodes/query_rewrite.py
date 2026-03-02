"""
Query Rewrite Agent Node
查询重写节点：将用户自然语言查询重写为更清晰的查询
"""
import logging
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from agents.text_to_sql.types import TextToSQLState

logger = logging.getLogger(__name__)


class QueryRewriteNode:
    """查询重写节点"""

    def __init__(self, llm: ChatOpenAI):
        self.llm = llm

    async def rewrite(self, state: TextToSQLState) -> TextToSQLState:
        """
        重写用户查询

        Args:
            state: 当前状态

        Returns:
            更新后的状态
        """
        user_query = state.get("user_query", "")
        database_schema = state.get("database_schema", {})

        if not user_query.strip():
            state["error"] = "用户查询不能为空"
            return state

        try:
            system_prompt = self._get_system_prompt(database_schema)
            user_prompt = self._get_user_prompt(user_query)

            response = await self.llm.ainvoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt)
            ])

            rewritten_query = response.content.strip()

            # 移除可能的 markdown 标记
            if rewritten_query.startswith("```"):
                rewritten_query = rewritten_query.split("\n", 1)[1]
            if rewritten_query.endswith("```"):
                rewritten_query = rewritten_query.rsplit("\n", 1)[0]

            state["rewritten_query"] = rewritten_query.strip()
            state["iterations"] = state.get("iterations", 0) + 1

            logger.info(f"Query rewritten: '{user_query}' -> '{rewritten_query}'")

        except Exception as e:
            logger.error(f"Error rewriting query: {e}")
            # 失败时使用原始查询
            state["rewritten_query"] = user_query
            state["iterations"] = state.get("iterations", 0) + 1

        return state

    def _get_system_prompt(self, database_schema: Dict) -> str:
        """获取系统提示词"""
        schema_info = ""
        if database_schema:
            tables = database_schema.get("tables", [])
            if tables:
                schema_info = "\n可用的数据表：\n"
                for table in tables[:10]:  # 限制显示数量
                    schema_info += f"  - {table.get('name', 'unknown')}: {table.get('description', '')}\n"

        return f"""你是一个查询重写专家。你的任务是将用户的自然语言查询重写为更清晰、更具体的查询。

{schema_info}

重写原则：
1. 保持用户的原始意图
2. 使查询更加明确和具体
3. 补充隐含的时间范围、条件等信息
4. 规范化专业术语
5. 保持简洁，不要添加不必要的修饰

输出格式：
直接输出重写后的查询，不要包含任何解释或说明。"""

    def _get_user_prompt(self, user_query: str) -> str:
        """获取用户提示词"""
        return f"""请重写以下查询：

原始查询：{user_query}

重写后的查询："""
