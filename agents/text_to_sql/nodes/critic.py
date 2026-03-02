"""
Critic Agent Node
审查节点：对生成的 SQL 进行高级审查
"""
import logging
import json
from typing import Dict, Any, List
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from agents.text_to_sql.types import TextToSQLState

logger = logging.getLogger(__name__)


class CriticNode:
    """SQL 审查节点"""

    def __init__(self, llm: ChatOpenAI):
        self.llm = llm

    async def review(self, state: TextToSQLState) -> TextToSQLState:
        """
        审查生成的 SQL

        Args:
            state: 当前状态

        Returns:
            更新后的状态
        """
        query = state.get("rewritten_query", state.get("user_query", ""))
        sql = state.get("final_sql")
        database_schema = state.get("database_schema", {})

        if not sql:
            state["error"] = "没有需要审查的 SQL"
            return state

        try:
            review_result = await self._review_sql(query, sql, database_schema)

            if review_result.get("approved"):
                logger.info("SQL review passed")
            else:
                logger.warning(f"SQL review issues: {review_result.get('issues', [])}")
                # 将问题添加到元数据中
                state["metadata"]["review_issues"] = review_result.get("issues", [])

        except Exception as e:
            logger.error(f"Error in SQL review: {e}")

        state["iterations"] = state.get("iterations", 0) + 1
        return state

    async def _review_sql(
        self,
        query: str,
        sql: str,
        database_schema: Dict
    ) -> Dict[str, Any]:
        """使用 LLM 审查 SQL"""

        schema_info = self._format_schema(database_schema)

        system_prompt = """你是一个 SQL 审查专家。请审查生成的 SQL 是否满足用户查询需求。

审查要点：
1. SQL 是否正确回答了用户查询
2. 使用的表和字段是否存在于数据库中
3. SQL 语法是否正确
4. 是否有潜在的性能问题（如全表扫描）
5. 是否有安全风险（如 SQL 注入）
6. 是否需要添加 LIMIT 限制结果数量

返回 JSON 格式：
{
    "approved": true/false,
    "issues": ["问题1", "问题2"],
    "suggestions": ["建议1", "建议2"],
    "confidence": 0.9
}"""

        user_prompt = f"""用户查询：{query}

生成的 SQL：
{sql}

数据库结构：
{schema_info}

请审查以上 SQL。"""

        response = await self.llm.ainvoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ])

        content = response.content.strip()
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()

        try:
            return json.loads(content)
        except json.JSONDecodeError:
            # 解析失败时返回默认值
            return {
                "approved": True,
                "issues": [],
                "suggestions": [],
                "confidence": 0.7
            }

    def _format_schema(self, database_schema: Dict) -> str:
        """格式化数据库结构"""
        if not database_schema:
            return "数据库结构未知"

        tables = database_schema.get("tables", [])
        if not tables:
            return "数据库结构未知"

        table_names = [t.get("name", "unknown") for t in tables[:20]]
        return "可用表: " + ", ".join(table_names)
