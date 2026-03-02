"""
SQL Memory RAG Agent Node
记忆检索节点：从历史 SQL 记忆中检索相似的查询
"""
import logging
import json
from typing import Dict, Any, List, Optional
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.messages import HumanMessage, SystemMessage

from agents.text_to_sql.types import TextToSQLState, SQLMemory

logger = logging.getLogger(__name__)


class MemoryRetrievalNode:
    """记忆检索节点"""

    def __init__(
        self,
        llm: ChatOpenAI,
        embeddings: OpenAIEmbeddings,
        memory_store: Optional[List[SQLMemory]] = None
    ):
        self.llm = llm
        self.embeddings = embeddings
        self.memory_store = memory_store or []

    async def retrieve(self, state: TextToSQLState) -> TextToSQLState:
        """
        检索相似的历史 SQL

        Args:
            state: 当前状态

        Returns:
            更新后的状态
        """
        query = state.get("rewritten_query", state.get("user_query", ""))

        if not query:
            state["similar_sqls"] = []
            return state

        try:
            # 方法1：向量检索
            similar_by_embedding = await self._retrieve_by_embedding(query)

            # 方法2：语义检索（LLM）
            similar_by_semantic = await self._retrieve_by_semantic(query)

            # 合并结果并去重
            combined = self._merge_results(similar_by_embedding, similar_by_semantic)

            # 按相关性排序
            combined = sorted(combined, key=lambda x: x.get("score", 0), reverse=True)

            # 限制返回数量
            state["similar_sqls"] = combined[:5]
            state["iterations"] = state.get("iterations", 0) + 1

            logger.info(f"Retrieved {len(state['similar_sqls'])} similar SQLs")

        except Exception as e:
            logger.error(f"Error retrieving memory: {e}")
            state["similar_sqls"] = []
            state["iterations"] = state.get("iterations", 0) + 1

        return state

    async def _retrieve_by_embedding(self, query: str) -> List[Dict]:
        """基于向量嵌入检索"""
        if not self.memory_store:
            return []

        try:
            # OpenAIEmbeddings 使用 embed_documents 或 embed_query
            query_embedding = self.embeddings.embed_query(query)

            results = []
            for memory in self.memory_store:
                memory_embedding = memory.get("embedding")
                if not memory_embedding:
                    continue

                similarity = self._cosine_similarity(query_embedding, memory_embedding)

                results.append({
                    "nl_query": memory["nl_query"],
                    "sql": memory["sql"],
                    "score": similarity,
                    "usage_count": memory.get("usage_count", 0),
                    "success_rate": memory.get("success_rate", 0)
                })

            return sorted(results, key=lambda x: x["score"], reverse=True)

        except Exception as e:
            logger.error(f"Embedding retrieval error: {e}")
            return []

    async def _retrieve_by_semantic(self, query: str) -> List[Dict]:
        """基于语义检索（使用 LLM）"""
        if not self.memory_store:
            return []

        # 构建候选 SQL 列表
        candidates = "\n".join([
            f"{i+1}. 查询: {m['nl_query']}\n   SQL: {m['sql']}\n"
            for i, m in enumerate(self.memory_store[:20])
        ])

        system_prompt = """你是一个 SQL 查询匹配专家。请根据用户查询，从候选 SQL 列表中找出最相关的查询。

返回 JSON 格式：
{
    "matches": [
        {"index": 1, "reason": "匹配原因", "score": 0.9}
    ]
}

评分标准：
- 0.9-1.0: 完全匹配，可以直接使用
- 0.7-0.9: 高度相关，需要小幅修改
- 0.5-0.7: 部分相关，需要较大修改
- 0.0-0.5: 相关性较低"""

        user_prompt = f"""用户查询：{query}

候选 SQL 列表：
{candidates}

请找出最相关的 1-3 个查询。"""

        try:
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

            matches = []
            for match in result.get("matches", []):
                idx = match.get("index", 1) - 1
                if 0 <= idx < len(self.memory_store):
                    memory = self.memory_store[idx]
                    matches.append({
                        "nl_query": memory["nl_query"],
                        "sql": memory["sql"],
                        "score": match.get("score", 0.5),
                        "reason": match.get("reason", "")
                    })

            return matches

        except Exception as e:
            logger.error(f"Semantic retrieval error: {e}")
            return []

    def _merge_results(
        self,
        embedding_results: List[Dict],
        semantic_results: List[Dict]
    ) -> List[Dict]:
        """合并检索结果"""
        seen = set()
        merged = []

        for result in embedding_results + semantic_results:
            sql = result.get("sql", "")
            if sql and sql not in seen:
                seen.add(sql)
                merged.append(result)

        return merged

    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        """计算余弦相似度"""
        try:
            dot_product = sum(x * y for x, y in zip(a, b))
            norm_a = sum(x * x for x in a) ** 0.5
            norm_b = sum(y * y for y in b) ** 0.5
            return dot_product / (norm_a * norm_b) if norm_a * norm_b > 0 else 0
        except:
            return 0

    def add_memory(self, nl_query: str, sql: str, database_schema_hash: str = ""):
        """添加新的记忆"""
        try:
            embedding = self.embeddings.embed_query(nl_query)

            memory = SQLMemory(
                nl_query=nl_query,
                sql=sql,
                embedding=embedding,
                usage_count=0,
                success_rate=1.0,
                created_at="",
                last_used="",
                database_schema_hash=database_schema_hash
            )
            self.memory_store.append(memory)
        except Exception as e:
            logger.error(f"Error adding memory: {e}")
