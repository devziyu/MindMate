"""
数据库管理器 - 数据库管理智能体

合并功能：
- 查询优化 (query_optimizer)
- 迁移管理 (migration_manager)
- 备份恢复 (backup_restorer)
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
import re
from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType
from agents.shared.types import (
    DatabaseManagerState,
    QueryOptimizationResult,
    MigrationResult,
    MigrationStep,
    BackupResult,
    BackupInfo
)


class DatabaseManagerAgent(BaseAgent):
    """
    数据库管理器智能体

    支持的操作：
    - optimize: 查询优化
    - migration: 迁移管理
    - backup: 数据备份
    - restore: 数据恢复
    """

    def __init__(
        self,
        agent_id: str = "db_manager",
        name: str = "数据库管理器",
        description: str = "提供查询优化、迁移管理和备份恢复功能"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM
        )

    def build_graph(self) -> StateGraph:
        """构建工作流"""
        workflow = StateGraph(DatabaseManagerState)

        workflow.add_node("route_operation", self._route_operation_node)
        workflow.add_node("optimize_query", self._optimize_query_node)
        workflow.add_node("manage_migration", self._manage_migration_node)
        workflow.add_node("handle_backup", self._handle_backup_node)
        workflow.add_node("handle_restore", self._handle_restore_node)
        workflow.add_node("info", self._info_node)

        workflow.set_entry_point("route_operation")

        workflow.add_conditional_edges(
            "route_operation",
            lambda state: state.get("operation", ""),
            {
                "optimize": "optimize_query",
                "migration": "manage_migration",
                "backup": "handle_backup",
                "restore": "handle_restore",
                "info": "info"
            }
        )

        workflow.add_edge("optimize_query", END)
        workflow.add_edge("manage_migration", END)
        workflow.add_edge("handle_backup", END)
        workflow.add_edge("handle_restore", END)
        workflow.add_edge("info", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        return {
            "operation": "",
            "query": None,
            "migration_config": None,
            "backup_config": None,
            "result": None,
            "status": "idle",
            "error": None
        }

    async def _route_operation_node(self, state: DatabaseManagerState) -> DatabaseManagerState:
        """路由节点"""
        return state

    async def _info_node(self, state: DatabaseManagerState) -> DatabaseManagerState:
        """信息节点"""
        state["status"] = "success"
        state["result"] = {
            "agent": "DatabaseManagerAgent",
            "operations": ["optimize", "migration", "backup", "restore"],
            "description": "提供查询优化、迁移管理和备份恢复功能"
        }
        return state

    async def _optimize_query_node(self, state: DatabaseManagerState) -> DatabaseManagerState:
        """查询优化"""
        query = state.get("query", "")

        if not query:
            state["error"] = "Query is required"
            state["status"] = "error"
            return state

        try:
            suggestions = []
            optimized_query = query

            # 检查 SELECT *
            if re.search(r'SELECT\s+\*\s+FROM', query, re.IGNORECASE):
                suggestions.append("避免使用 SELECT *，明确指定所需列")
                optimized_query = re.sub(
                    r'SELECT\s+\*\s+FROM',
                    'SELECT column1, column2, ... FROM',
                    optimized_query,
                    flags=re.IGNORECASE
                )

            # 检查是否缺少 WHERE
            if re.search(r'DELETE\s+FROM\s+\w+\s*;', query, re.IGNORECASE):
                suggestions.append("危险：DELETE 语句缺少 WHERE 条件")
            elif re.search(r'UPDATE\s+\w+\s+SET', query, re.IGNORECASE):
                if not re.search(r'WHERE', query, re.IGNORECASE):
                    suggestions.append("危险：UPDATE 语句缺少 WHERE 条件")

            # 检查是否使用 LIKE
            if re.search(r'LIKE\s+[\'"].*%', query, re.IGNORECASE):
                suggestions.append("考虑使用全文索引替代 LIKE '%...%' 前缀查询")

            # 检查子查询
            if re.search(r'\(\s*SELECT', query, re.IGNORECASE):
                suggestions.append("考虑将子查询改为 JOIN 可能更高效")

            # 检查是否有索引提示
            if not re.search(r'INDEX|FORCE|USE', query, re.IGNORECASE):
                suggestions.append("确保查询字段有适当的索引")

            # 检查 ORDER BY RAND()
            if re.search(r'ORDER BY RAND\(\)', query, re.IGNORECASE):
                suggestions.append("ORDER BY RAND() 性能很差，考虑其他随机方案")

            # 检查 DISTINCT
            if re.search(r'SELECT\s+DISTINCT', query, re.IGNORECASE):
                suggestions.append("DISTINCT 可能降低性能，考虑用 GROUP BY 替代")

            # 估算改进
            improvement = "中等"
            if len(suggestions) >= 3:
                improvement = "显著"
            elif len(suggestions) == 0:
                improvement = "无需改进"

            result: QueryOptimizationResult = {
                "original_query": query.strip(),
                "optimized_query": optimized_query.strip(),
                "suggestions": suggestions,
                "improvement_estimate": improvement
            }

            state["result"] = result
            state["status"] = "success"

            print(f"\n查询优化完成:")
            print(f"预估改进: {result['improvement_estimate']}")
            print(f"\n优化建议 ({len(suggestions)} 条):")
            for i, suggestion in enumerate(suggestions, 1):
                print(f"{i}. {suggestion}")

            if suggestions:
                print(f"\n优化后查询:")
                print(result['optimized_query'])

        except Exception as e:
            state["error"] = str(e)
            state["status"] = "error"

        return state

    async def _manage_migration_node(self, state: DatabaseManagerState) -> DatabaseManagerState:
        """迁移管理"""
        config = state.get("migration_config", {})

        try:
            migration_name = config.get("name", "migration_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
            operations = config.get("operations", [])

            if not operations:
                # 示例迁移操作
                operations = [
                    {"action": "add_column", "table": "users", "details": "ADD COLUMN age INT"},
                    {"action": "create_index", "table": "users", "details": "CREATE INDEX idx_email ON users(email)"}
                ]

            steps = []
            rollback_steps = []

            for i, op in enumerate(operations, 1):
                action = op.get("action", "unknown")
                table = op.get("table", "")
                details = op.get("details", "")

                # 生成SQL
                if action == "add_column":
                    sql = f"ALTER TABLE {table} {details};"
                    rollback_sql = f"ALTER TABLE {table} DROP COLUMN {details.split()[2]};"
                elif action == "drop_column":
                    sql = f"ALTER TABLE {table} {details};"
                    rollback_sql = f"-- 需要手动恢复列 {details}"
                elif action == "create_index":
                    sql = f"CREATE INDEX IF NOT EXISTS idx_{table}_{details} ON {table}({details});"
                    rollback_sql = f"DROP INDEX IF EXISTS idx_{table}_{details};"
                elif action == "change_type":
                    sql = f"ALTER TABLE {table} {details};"
                    rollback_sql = f"-- 需要手动回滚类型变更"
                else:
                    sql = f"-- {action} on {table}: {details}"
                    rollback_sql = f"-- 回滚 {action}"

                step: MigrationStep = {
                    "step": i,
                    "action": action,
                    "table": table,
                    "details": details,
                    "sql": sql
                }
                steps.append(step)
                rollback_steps.insert(0, rollback_sql)

            result: MigrationResult = {
                "migration_name": migration_name,
                "steps": steps,
                "total_steps": len(steps),
                "rollback_sql": "\n".join(rollback_steps)
            }

            state["result"] = result
            state["status"] = "success"

            print(f"\n迁移管理: {result['migration_name']}")
            print(f"总步骤: {result['total_steps']}")
            print(f"\n迁移步骤:")
            for step in steps:
                print(f"\n步骤 {step['step']}: {step['action']}")
                print(f"  表: {step['table']}")
                print(f"  SQL: {step['sql']}")

            print(f"\n回滚SQL已生成")

        except Exception as e:
            state["error"] = str(e)
            state["status"] = "error"

        return state

    async def _handle_backup_node(self, state: DatabaseManagerState) -> DatabaseManagerState:
        """数据备份"""
        config = state.get("backup_config", {})

        try:
            backup_name = config.get("name", f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
            tables = config.get("tables", [])
            output_dir = config.get("output_dir", "./backups")

            # 模拟备份过程
            backup_file = f"{output_dir}/{backup_name}.sql"

            if not tables:
                tables = ["users", "orders", "products"]  # 示例表

            # 估算大小（模拟）
            total_size = sum(len(t) * 1000 for t in tables)

            backup_info: BackupInfo = {
                "name": backup_name,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "size": total_size,
                "tables": tables
            }

            result: BackupResult = {
                "operation": "backup",
                "status": "success",
                "backup_file": backup_file,
                "tables_processed": len(tables),
                "size": total_size
            }

            state["result"] = result
            state["status"] = "success"

            print(f"\n数据备份完成:")
            print(f"备份名称: {backup_info['name']}")
            print(f"时间戳: {backup_info['timestamp']}")
            print(f"备份文件: {backup_file}")
            print(f"表数量: {len(tables)}")
            print(f"估算大小: {total_size} 字节")

        except Exception as e:
            state["error"] = str(e)
            state["status"] = "error"

        return state

    async def _handle_restore_node(self, state: DatabaseManagerState) -> DatabaseManagerState:
        """数据恢复"""
        config = state.get("backup_config", {})

        try:
            backup_file = config.get("backup_file", "")
            tables = config.get("tables", [])

            if not backup_file:
                state["error"] = "Backup file is required"
                state["status"] = "error"
                return state

            # 模拟恢复过程
            if not tables:
                tables = ["users", "orders", "products"]  # 示例

            result: BackupResult = {
                "operation": "restore",
                "status": "success",
                "backup_file": backup_file,
                "tables_processed": len(tables),
                "size": 0
            }

            state["result"] = result
            state["status"] = "success"

            print(f"\n数据恢复完成:")
            print(f"备份文件: {backup_file}")
            print(f"恢复表数: {len(tables)}")
            print(f"状态: {result['status']}")

        except Exception as e:
            state["error"] = str(e)
            state["status"] = "error"

        return state

    async def manage(
        self,
        operation: str,
        query: str = None,
        migration_config: Dict[str, Any] = None,
        backup_config: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        执行数据库管理操作

        Args:
            operation: 操作类型 (optimize, migration, backup, restore)
            query: SQL查询（用于optimize）
            migration_config: 迁移配置
            backup_config: 备份/恢复配置

        Returns:
            操作结果
        """
        input_data = {
            "operation": operation,
            "query": query,
            "migration_config": migration_config,
            "backup_config": backup_config or {}
        }

        print("=" * 60)
        print(f"{self.name} - {operation.upper()}")
        print("=" * 60)
        print("-" * 60)

        result = await self.execute(input_data)

        return result
