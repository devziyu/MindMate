"""
数据种子器 - 测试数据和结构管理智能体

合并功能：
- 测试数据生成 (data_seed)
- 结构比较 (schema_comparator)
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
import random
import string
from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType
from agents.shared.types import (
    DataSeederState,
    SeedResult,
    SeedRecord,
    SchemaComparisonResult,
    SchemaDifference
)


class DataSeederAgent(BaseAgent):
    """
    数据种子器智能体

    支持的操作：
    - generate: 生成测试数据
    - insert: 插入种子数据
    - compare: 比较数据库结构
    """

    # 常用数据模板
    NAMES = [
        "张伟", "李娜", "王芳", "刘洋", "陈静", "杨明", "赵强", "黄丽",
        "Alice", "Bob", "Charlie", "David", "Emma", "Frank", "Grace"
    ]

    EMAILS = [
        "example@email.com", "test@domain.com", "user@mail.org",
        "admin@system.com", "contact@company.com"
    ]

    CITIES = [
        "北京", "上海", "广州", "深圳", "杭州", "成都", "武汉", "西安",
        "New York", "London", "Tokyo", "Paris", "Sydney"
    ]

    def __init__(
        self,
        agent_id: str = "data_seeder",
        name: str = "数据种子器",
        description: str = "提供测试数据生成和数据库结构比较功能"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM
        )

    def build_graph(self) -> StateGraph:
        """构建工作流"""
        workflow = StateGraph(DataSeederState)

        workflow.add_node("route_operation", self._route_operation_node)
        workflow.add_node("generate_data", self._generate_data_node)
        workflow.add_node("insert_data", self._insert_data_node)
        workflow.add_node("compare_schema", self._compare_schema_node)
        workflow.add_node("info", self._info_node)

        workflow.set_entry_point("route_operation")

        workflow.add_conditional_edges(
            "route_operation",
            lambda state: state.get("operation", ""),
            {
                "generate": "generate_data",
                "insert": "insert_data",
                "compare": "compare_schema",
                "info": "info"
            }
        )

        workflow.add_edge("generate_data", END)
        workflow.add_edge("insert_data", END)
        workflow.add_edge("compare_schema", END)
        workflow.add_edge("info", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        return {
            "operation": "",
            "table_config": None,
            "seed_config": None,
            "comparison_config": None,
            "result": None,
            "status": "idle",
            "error": None
        }

    async def _route_operation_node(self, state: DataSeederState) -> DataSeederState:
        """路由节点"""
        return state

    async def _info_node(self, state: DataSeederState) -> DataSeederState:
        """信息节点"""
        state["status"] = "success"
        state["result"] = {
            "agent": "DataSeederAgent",
            "operations": ["generate", "insert", "compare"],
            "description": "提供测试数据生成和数据库结构比较功能"
        }
        return state

    async def _generate_data_node(self, state: DataSeederState) -> DataSeederState:
        """生成测试数据"""
        config = state.get("table_config", {})

        try:
            table_name = config.get("table_name", "users")
            record_count = config.get("record_count", 10)
            columns = config.get("columns", [])

            if not columns:
                # 默认列配置
                columns = [
                    {"name": "id", "type": "int", "primary": True},
                    {"name": "name", "type": "string"},
                    {"name": "email", "type": "string"},
                    {"name": "age", "type": "int"},
                    {"name": "city", "type": "string"},
                    {"name": "created_at", "type": "datetime"}
                ]

            records = []
            for i in range(record_count):
                record = {}
                for col in columns:
                    col_name = col["name"]
                    col_type = col.get("type", "string")

                    if col_type == "int":
                        if col.get("primary"):
                            record[col_name] = i + 1
                        else:
                            record[col_name] = random.randint(18, 80)
                    elif col_type == "string":
                        if "email" in col_name:
                            record[col_name] = f"user{i+1}@{random.choice(['email.com', 'mail.org', 'test.net'])}"
                        elif "name" in col_name:
                            record[col_name] = random.choice(self.NAMES)
                        elif "city" in col_name:
                            record[col_name] = random.choice(self.CITIES)
                        else:
                            record[col_name] = ''.join(random.choices(string.ascii_letters, k=10))
                    elif col_type == "datetime":
                        record[col_name] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    elif col_type == "float":
                        record[col_name] = round(random.uniform(0, 1000), 2)
                    elif col_type == "boolean":
                        record[col_name] = random.choice([True, False])
                    else:
                        record[col_name] = None

                records.append(record)

            result: SeedResult = {
                "operation": "generate",
                "table": table_name,
                "records_generated": len(records),
                "records_inserted": 0,
                "duration": 0.0
            }

            # 将记录添加到结果中
            state["result"] = {**result, "records": records}
            state["status"] = "success"

            print(f"\n数据生成完成:")
            print(f"表名: {table_name}")
            print(f"记录数: {len(records)}")
            print(f"\n示例数据:")
            for i, rec in enumerate(records[:3], 1):
                print(f"\n记录 {i}:")
                for k, v in rec.items():
                    print(f"  {k}: {v}")

            if len(records) > 3:
                print(f"\n... 还有 {len(records) - 3} 条记录")

        except Exception as e:
            state["error"] = str(e)
            state["status"] = "error"

        return state

    async def _insert_data_node(self, state: DataSeederState) -> DataSeederState:
        """插入种子数据"""
        config = state.get("seed_config", {})

        try:
            table_name = config.get("table_name", "users")
            records = config.get("records", [])

            if not records:
                # 如果没有提供记录，生成一些示例
                records = [
                    {"id": 1, "name": "张三", "email": "zhangsan@email.com", "age": 25, "city": "北京"},
                    {"id": 2, "name": "李四", "email": "lisi@email.com", "age": 30, "city": "上海"},
                    {"id": 3, "name": "王五", "email": "wangwu@email.com", "age": 28, "city": "深圳"}
                ]

            # 模拟插入（实际会连接数据库）
            inserted_count = len(records)

            result: SeedResult = {
                "operation": "insert",
                "table": table_name,
                "records_generated": 0,
                "records_inserted": inserted_count,
                "duration": round(len(records) * 0.01, 2)  # 模拟耗时
            }

            state["result"] = result
            state["status"] = "success"

            print(f"\n数据插入完成:")
            print(f"表名: {table_name}")
            print(f"插入记录: {inserted_count} 条")
            print(f"耗时: {result['duration']} 秒")

            if inserted_count <= 10:
                print(f"\n插入的记录:")
                for rec in records:
                    print(f"  - {rec}")

        except Exception as e:
            state["error"] = str(e)
            state["status"] = "error"

        return state

    async def _compare_schema_node(self, state: DataSeederState) -> DataSeederState:
        """比较数据库结构"""
        config = state.get("comparison_config", {})

        try:
            source_schema = config.get("source_schema", {})
            target_schema = config.get("target_schema", {})

            if not source_schema or not target_schema:
                # 示例结构
                source_schema = {
                    "users": {
                        "columns": ["id", "name", "email", "created_at"],
                        "types": ["INT", "VARCHAR(100)", "VARCHAR(255)", "DATETIME"]
                    },
                    "orders": {
                        "columns": ["id", "user_id", "total", "status"],
                        "types": ["INT", "INT", "DECIMAL(10,2)", "VARCHAR(50)"]
                    }
                }

                target_schema = {
                    "users": {
                        "columns": ["id", "name", "email", "age", "created_at"],
                        "types": ["INT", "VARCHAR(100)", "VARCHAR(255)", "INT", "DATETIME"]
                    },
                    "orders": {
                        "columns": ["id", "user_id", "total", "status", "updated_at"],
                        "types": ["INT", "INT", "DECIMAL(10,2)", "VARCHAR(50)", "DATETIME"]
                    },
                    "products": {
                        "columns": ["id", "name", "price"],
                        "types": ["INT", "VARCHAR(200)", "DECIMAL(10,2)"]
                    }
                }

            differences = []
            source_tables = set(source_schema.keys())
            target_tables = set(target_schema.keys())

            # 检查新增的表
            for table in target_tables - source_tables:
                diff: SchemaDifference = {
                    "table": table,
                    "type": "added",
                    "details": f"表 {table} 在目标中存在但源中不存在"
                }
                differences.append(diff)

            # 检查删除的表
            for table in source_tables - target_tables:
                diff: SchemaDifference = {
                    "table": table,
                    "type": "removed",
                    "details": f"表 {table} 在源中存在但目标中不存在"
                }
                differences.append(diff)

            # 检查共有表的列差异
            for table in source_tables & target_tables:
                source_cols = set(source_schema[table]["columns"])
                target_cols = set(target_schema[table]["columns"])

                for col in target_cols - source_cols:
                    diff: SchemaDifference = {
                        "table": table,
                        "type": "modified",
                        "details": f"列 {col} 被添加到表 {table}"
                    }
                    differences.append(diff)

                for col in source_cols - target_cols:
                    diff: SchemaDifference = {
                        "table": table,
                        "type": "modified",
                        "details": f"列 {col} 从表 {table} 中删除"
                    }
                    differences.append(diff)

            is_identical = len(differences) == 0
            summary = f"找到 {len(differences)} 处差异" if differences else "结构完全相同"

            result: SchemaComparisonResult = {
                "source": "source_schema",
                "target": "target_schema",
                "is_identical": is_identical,
                "differences": differences,
                "summary": summary
            }

            state["result"] = result
            state["status"] = "success"

            print(f"\n结构比较完成:")
            print(f"是否相同: {'是' if is_identical else '否'}")
            print(f"差异数量: {len(differences)}")
            print(f"\n差异详情:")

            if differences:
                for diff in differences[:10]:
                    print(f"\n表: {diff['table']}")
                    print(f"类型: {diff['type']}")
                    print(f"详情: {diff['details']}")
            else:
                print("  无差异")
            print(f"\n总结: {summary}")

        except Exception as e:
            state["error"] = str(e)
            state["status"] = "error"

        return state

    async def process(
        self,
        operation: str,
        table_config: Dict[str, Any] = None,
        seed_config: Dict[str, Any] = None,
        comparison_config: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        执行数据种子操作

        Args:
            operation: 操作类型 (generate, insert, compare)
            table_config: 表配置（用于generate）
            seed_config: 种子数据配置（用于insert）
            comparison_config: 比较配置（用于compare）

        Returns:
            操作结果
        """
        input_data = {
            "operation": operation,
            "table_config": table_config,
            "seed_config": seed_config,
            "comparison_config": comparison_config
        }

        print("=" * 60)
        print(f"{self.name} - {operation.upper()}")
        print("=" * 60)
        print("-" * 60)

        result = await self.execute(input_data)

        return result
