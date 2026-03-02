"""
Decision Agent Node
决策节点：决定是直接使用历史 SQL、调整 SQL 还是生成新的 SQL
"""
import logging
import json
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from agents.text_to_sql.types import TextToSQLState, DecisionType

logger = logging.getLogger(__name__)


class DecisionNode:
    """决策节点"""

    def __init__(self, llm: ChatOpenAI):
        self.llm = llm

    async def decide(self, state: TextToSQLState) -> TextToSQLState:
        """
        决策：使用现有 SQL、调整 SQL 还是生成新 SQL

        Args:
            state: 当前状态

        Returns:
            更新后的状态
        """
        query = state.get("rewritten_query", state.get("user_query", ""))
        similar_sqls = state.get("similar_sqls", [])

        if not similar_sqls:
            # 没有相似的历史 SQL，需要生成新的
            state["decision"] = DecisionType.NEW
            state["selected_sql"] = None
            logger.info("Decision: NEW (no similar SQLs found)")
            return state

        try:
            # 使用 LLM 进行决策
            decision_result = await self._llm_decision(query, similar_sqls)

            state["decision"] = DecisionType(decision_result["decision"])
            state["selected_sql"] = decision_result.get("selected_sql")

            # 格式化日志输出
            decision_val = state.get("decision", {}).value if hasattr(state.get("decision", {}), "value") else state.get("decision")
            selected_sql = state.get("selected_sql")
            sql_preview = selected_sql[:50] if selected_sql else "None"
            logger.info(f"Decision: {decision_val}, SQL: {sql_preview}...")

        except Exception as e:
            logger.error(f"Error in decision: {e}")
            # 默认选择评分最高的
            if similar_sqls and similar_sqls[0]["score"] > 0.8:
                state["decision"] = DecisionType.EXACT
                state["selected_sql"] = similar_sqls[0]["sql"]
            else:
                state["decision"] = DecisionType.NEW
                state["selected_sql"] = None

        state["iterations"] = state.get("iterations", 0) + 1
        return state

    async def _llm_decision(self, query: str, similar_sqls: list) -> Dict[str, Any]:
        """使用 LLM 进行决策"""

        # 构建候选 SQL 列表
        candidates = "\n".join([
            f"选项{i+1} (评分: {sql.get('score', 0):.2f}, 使用次数: {sql.get('usage_count', 0)}):\n"
            f"  原始查询: {sql.get('nl_query', '')}\n"
            f"  SQL: {sql.get('sql', '')}\n"
            for i, sql in enumerate(similar_sqls[:3])
        ])

        system_prompt = """你是一个 SQL 匹配决策专家。请根据用户查询和候选 SQL 列表，做出决策。

返回 JSON 格式：
{
    "decision": "exact" | "adjust" | "new",
    "selected_sql": "选中的SQL语句（如果decision为exact或adjust）",
    "reason": "决策原因"
}

决策标准：
1. exact (直接使用): 候选 SQL 与用户查询完全匹配，可以直接使用
2. adjust (需要调整): 候选 SQL 与用户查询高度相关，但需要调整部分条件
3. new (生成新的): 候选 SQL 与用户查询相关性较低，需要生成全新的 SQL

注意：
- 只有当评分 > 0.8 且语义完全匹配时才选择 exact
- 当评分在 0.6-0.8 之间且结构相似时选择 adjust
- 其他情况选择 new"""

        user_prompt = f"""用户查询：{query}

候选 SQL 列表：
{candidates}

请做出决策。"""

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

        result = json.loads(content)

        # 如果 decision 是 exact 或 adjust，确保选中了 SQL
        if result.get("decision") in ["exact", "adjust"]:
            if not result.get("selected_sql"):
                # 使用评分最高的
                result["selected_sql"] = similar_sqls[0]["sql"]
        else:
            result["selected_sql"] = None

        return result
