"""
Memory Writer Agent Node
记忆写入节点：将 NL 查询和 SQL 存储到记忆中
"""
import logging
import hashlib
import json
from datetime import datetime
from typing import Dict, Any, List, Optional

from agents.text_to_sql.types import TextToSQLState, SQLMemory

logger = logging.getLogger(__name__)


class MemoryWriterNode:
    """记忆写入节点"""

    def __init__(self, memory_store: Optional[List[SQLMemory]] = None):
        """
        初始化记忆写入器

        Args:
            memory_store: 记忆存储列表
        """
        self.memory_store = memory_store or []

    async def write(self, state: TextToSQLState) -> TextToSQLState:
        """
        将查询和 SQL 存储到记忆中

        Args:
            state: 当前状态

        Returns:
            更新后的状态
        """
        # 只在执行成功时存储
        if state.get("execution_error"):
            logger.info("Skipping memory write due to execution error")
            return state

        user_query = state.get("user_query", "")
        rewritten_query = state.get("rewritten_query", "")
        final_sql = state.get("final_sql")
        execution_result = state.get("execution_result")

        if not user_query or not final_sql:
            logger.info("Skipping memory write: missing query or SQL")
            return state

        try:
            # 计算数据库 schema 哈希
            database_schema = state.get("database_schema", {})
            schema_hash = self._compute_schema_hash(database_schema)

            # 检查是否已存在相似的记录
            existing = self._find_existing(user_query, final_sql, schema_hash)
            if existing:
                # 更新现有记录
                existing["usage_count"] = existing.get("usage_count", 0) + 1
                existing["last_used"] = datetime.now().isoformat()
                # 如果执行成功，提高成功率
                if execution_result and not state.get("execution_error"):
                    existing["success_rate"] = (
                        existing.get("success_rate", 0.5) * 0.9 + 1.0 * 0.1
                    )
                logger.info(f"Updated existing memory entry: {existing['nl_query'][:30]}...")
            else:
                # 创建新记录
                memory = SQLMemory(
                    nl_query=rewritten_query or user_query,
                    sql=final_sql,
                    embedding=None,  # 需要在有 embedding 服务时设置
                    usage_count=1,
                    success_rate=1.0 if execution_result else 0.0,
                    created_at=datetime.now().isoformat(),
                    last_used=datetime.now().isoformat(),
                    database_schema_hash=schema_hash
                )
                self.memory_store.append(memory)
                logger.info(f"Stored new memory entry: {memory['nl_query'][:30]}...")

        except Exception as e:
            logger.error(f"Error writing to memory: {e}")

        state["iterations"] = state.get("iterations", 0) + 1
        return state

    def _compute_schema_hash(self, database_schema: Dict) -> str:
        """计算数据库 schema 的哈希值"""
        if not database_schema:
            return ""

        # 只使用表名和列名计算哈希
        schema_info = []
        for table in database_schema.get("tables", []):
            table_name = table.get("name", "")
            columns = [col.get("name", "") for col in table.get("columns", [])]
            schema_info.append(f"{table_name}:{','.join(columns)}")

        schema_str = "|".join(sorted(schema_info))
        return hashlib.md5(schema_str.encode()).hexdigest()

    def _find_existing(
        self,
        query: str,
        sql: str,
        schema_hash: str
    ) -> Optional[SQLMemory]:
        """查找现有的相似记录"""
        query_lower = query.lower().strip()
        sql_normalized = sql.lower().strip()

        for memory in self.memory_store:
            # 检查 schema 匹配
            if memory.get("database_schema_hash") != schema_hash:
                continue

            # 检查查询相似度
            memory_query = memory.get("nl_query", "").lower().strip()
            if query_lower == memory_query:
                return memory

            # 检查 SQL 相似度
            memory_sql = memory.get("sql", "").lower().strip()
            if sql_normalized == memory_sql:
                return memory

        return None

    def get_memory_store(self) -> List[SQLMemory]:
        """获取记忆存储"""
        return self.memory_store

    def load_memory(self, memory_data: List[Dict]) -> None:
        """加载记忆数据"""
        self.memory_store = memory_data

    def export_memory(self) -> List[Dict]:
        """导出记忆数据"""
        return list(self.memory_store)

    def clear_memory(self) -> None:
        """清空记忆"""
        self.memory_store.clear()

    def get_stats(self) -> Dict[str, Any]:
        """获取记忆统计信息"""
        if not self.memory_store:
            return {
                "total_entries": 0,
                "total_usage": 0,
                "avg_success_rate": 0
            }

        total_usage = sum(m.get("usage_count", 0) for m in self.memory_store)
        avg_success = sum(
            m.get("success_rate", 0) for m in self.memory_store
        ) / len(self.memory_store)

        return {
            "total_entries": len(self.memory_store),
            "total_usage": total_usage,
            "avg_success_rate": avg_success,
            "most_used": sorted(
                self.memory_store,
                key=lambda x: x.get("usage_count", 0),
                reverse=True
            )[:5]
        }
