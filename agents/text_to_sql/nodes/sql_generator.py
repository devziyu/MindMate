"""
SQL Generator Node
SQL 生成节点：根据自然语言查询生成 SQL 语句
"""
import logging
import json
from typing import Dict, Any, Optional
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from agents.text_to_sql.types import TextToSQLState

logger = logging.getLogger(__name__)


class SQLGeneratorNode:
    """SQL 生成节点"""

    def __init__(self, llm: ChatOpenAI):
        self.llm = llm

    async def generate(self, state: TextToSQLState) -> TextToSQLState:
        """
        生成 SQL 语句

        Args:
            state: 当前状态

        Returns:
            更新后的状态
        """
        query = state.get("rewritten_query", state.get("user_query", ""))
        database_schema = state.get("database_schema", {})
        decision = state.get("decision")
        selected_sql = state.get("selected_sql")

        try:
            if decision == "exact":
                # 直接使用选中的 SQL
                state["generated_sql"] = selected_sql
                state["final_sql"] = selected_sql

            elif decision == "adjust":
                # 基于选中的 SQL 进行调整
                adjusted_sql = await self._adjust_sql(query, selected_sql, database_schema)
                state["adjusted_sql"] = adjusted_sql
                state["final_sql"] = adjusted_sql

            else:  # decision == "new"
                # 生成全新的 SQL
                new_sql = await self._generate_new_sql(query, database_schema)
                state["generated_sql"] = new_sql
                state["final_sql"] = new_sql

            logger.info(f"SQL generated: {state['final_sql'][:100]}...")

        except Exception as e:
            logger.error(f"Error generating SQL: {e}")
            state["error"] = f"SQL 生成失败: {str(e)}"

        state["iterations"] = state.get("iterations", 0) + 1
        return state

    async def _adjust_sql(
        self,
        query: str,
        base_sql: str,
        database_schema: Dict
    ) -> str:
        """调整现有的 SQL"""

        system_prompt = """你是一个 SQL 调整专家。请根据用户查询，对给定的 SQL 进行调整。

调整原则：
1. 保持 SQL 的基本结构
2. 根据新的查询需求修改 WHERE 条件
3. 调整 SELECT 字段以匹配查询需求
4. 保持语法正确性

返回格式：
直接输出调整后的 SQL 语句，不要包含任何解释。"""

        user_prompt = f"""用户查询：{query}

原始 SQL：
{base_sql}

请调整以上 SQL 以满足用户查询需求。"""

        response = await self.llm.ainvoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ])

        sql = self._extract_sql(response.content)
        return sql

    async def _generate_new_sql(self, query: str, database_schema: Dict) -> str:
        """生成全新的 SQL"""

        schema_info = self._format_schema(database_schema)

        system_prompt = """你是一个 SQL 生成专家。请根据用户查询和数据库结构，生成正确的 SQL 语句。

生成原则：
1. 使用标准 SQL 语法
2. 只使用数据库中存在的表和字段
3. 添加适当的 WHERE 条件
4. 使用 LIMIT 限制结果数量（默认 100）
5. 对于聚合查询，使用 GROUP BY
6. 对于排序，使用 ORDER BY

返回格式：
直接输出 SQL 语句，不要包含任何解释。"""

        user_prompt = f"""用户查询：{query}

数据库结构：
{schema_info}

请生成 SQL 语句。"""

        response = await self.llm.ainvoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ])

        sql = self._extract_sql(response.content)
        return sql

    def _format_schema(self, database_schema: Dict) -> str:
        """格式化数据库结构"""
        if not database_schema:
            return "数据库结构未知"

        tables = database_schema.get("tables", [])
        if not tables:
            return "数据库结构未知"

        formatted = []
        for table in tables[:20]:  # 限制数量
            table_name = table.get("name", "unknown")
            description = table.get("description", "")
            columns = table.get("columns", [])

            table_info = f"表名: {table_name}"
            if description:
                table_info += f" ({description})"

            if columns:
                table_info += "\n  字段: " + ", ".join([
                    f"{col.get('name')} ({col.get('type', 'unknown')})"
                    for col in columns[:10]
                ])

            formatted.append(table_info)

        return "\n\n".join(formatted)

    def _extract_sql(self, content: str) -> str:
        """从 LLM 响应中提取 SQL"""
        sql = content.strip()

        # 移除 markdown 代码块
        if sql.startswith("```sql"):
            sql = sql[6:]
        elif sql.startswith("```"):
            sql = sql[3:]

        if sql.endswith("```"):
            sql = sql[:-3]

        # 移除注释
        lines = []
        for line in sql.split("\n"):
            stripped = line.strip()
            if stripped and not stripped.startswith("--"):
                lines.append(line)

        sql = "\n".join(lines).strip()

        return sql
