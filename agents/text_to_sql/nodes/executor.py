"""
SQL Executor Node
SQL 执行节点：执行 SQL 并返回结果
"""
import logging
from typing import Dict, Any, List, Optional, Union
import asyncio

from agents.text_to_sql.types import TextToSQLState

logger = logging.getLogger(__name__)


class SQLExecutorNode:
    """SQL 执行节点"""

    # 默认 MySQL 连接配置
    DEFAULT_MYSQL_CONFIG = {
        "host": "localhost",
        "port": 3306,
        "user": "root",
        "password": "admin",
        "charset": "utf8mb4",
        "autocommit": True
    }

    def __init__(self, mock_mode: bool = False, mysql_config: Optional[Dict] = None):
        """
        初始化执行器

        Args:
            mock_mode: 是否为模拟模式（不实际连接数据库）
            mysql_config: MySQL 连接配置，覆盖默认配置
        """
        self.mock_mode = mock_mode
        self._connection = None
        self.mysql_config = {**self.DEFAULT_MYSQL_CONFIG, **(mysql_config or {})}

    async def execute(self, state: TextToSQLState) -> TextToSQLState:
        """
        执行 SQL

        Args:
            state: 当前状态

        Returns:
            更新后的状态
        """
        sql = state.get("final_sql")

        if not sql:
            state["error"] = "没有需要执行的 SQL"
            state["execution_result"] = None
            return state

        # 检查用户是否已确认
        if not state.get("user_confirmed", False):
            state["execution_result"] = None
            state["execution_error"] = "等待用户确认"
            logger.info("Waiting for user confirmation before execution")
            return state

        try:
            if self.mock_mode:
                result = await self._mock_execute(sql, state)
            else:
                result = await self._real_execute(sql, state)

            state["execution_result"] = result
            state["row_count"] = len(result.get("rows", []))
            state["execution_error"] = None

            logger.info(f"SQL executed successfully, {state['row_count']} rows returned")

        except Exception as e:
            import traceback
            logger.error(f"Error executing SQL: {e}")
            logger.error(f"Traceback: {traceback.format_exc()}")
            state["execution_error"] = str(e)
            state["execution_result"] = None
            state["row_count"] = 0

        state["iterations"] = state.get("iterations", 0) + 1
        return state

    async def _mock_execute(self, sql: str, state: Dict) -> Dict[str, Any]:
        """
        模拟执行 SQL（用于测试）

        Args:
            sql: SQL 语句
            state: 当前状态

        Returns:
            模拟执行结果
        """
        # 模拟延迟
        await asyncio.sleep(0.1)

        sql_upper = sql.upper()

        # 根据查询类型返回不同的模拟数据
        if "COUNT" in sql_upper or "SUM" in sql_upper or "AVG" in sql_upper:
            # 聚合查询
            return {
                "columns": ["count", "total"],
                "rows": [[100, 5000]],
                "query": sql
            }

        elif "GROUP BY" in sql_upper:
            # 分组查询
            return {
                "columns": ["category", "count"],
                "rows": [
                    ["类别A", 45],
                    ["类别B", 32],
                    ["类别C", 23]
                ],
                "query": sql
            }

        else:
            # 普通查询
            rows = []
            for i in range(10):
                rows.append([
                    f"项目{i+1}",
                    f"值{i*10}",
                    i * 100
                ])

            return {
                "columns": ["name", "value", "amount"],
                "rows": rows,
                "query": sql
            }

    async def _real_execute(self, sql: str, state: Dict) -> Dict[str, Any]:
        """
        实际执行 SQL（连接 MySQL 数据库）

        Args:
            sql: SQL 语句
            state: 当前状态

        Returns:
            执行结果
        """
        # 获取连接参数，优先使用 state 中的，否则使用配置的
        connection_params = state.get("connection_params") or {}
        config = {**self.mysql_config, **connection_params}

        # 获取数据库名（从 state 或 connection_params）
        database = state.get("database") or config.get("database")

        if not database:
            # 尝试从 SQL 中解析数据库名（只匹配 db.table 格式）
            import re
            db_match = re.search(r'(?:FROM|JOIN|UPDATE|INSERT\s+INTO)\s+`?(\w+)`?\.`?(\w+)`?', sql.upper())
            if db_match:
                database = db_match.group(1).lower()
            else:
                raise ValueError("未指定数据库名，请在 state 中提供 database 字段")

        try:
            import aiomysql
        except ImportError:
            raise ImportError(
                "需要安装 aiomysql 库来连接 MySQL。"
                "请运行: pip install aiomysql"
            )

        async with aiomysql.create_pool(
            host=config["host"],
            port=config["port"],
            user=config["user"],
            password=config["password"],
            db=database,
            charset=config.get("charset", "utf8mb4"),
            autocommit=config.get("autocommit", True),
            minsize=1,
            maxsize=5
        ) as pool:
            async with pool.acquire() as conn:
                async with conn.cursor() as cursor:
                    await cursor.execute(sql)

                    # 判断是否为查询语句
                    sql_upper = sql.strip().upper()
                    if sql_upper.startswith("SELECT") or sql_upper.startswith("SHOW") or \
                       sql_upper.startswith("DESCRIBE") or sql_upper.startswith("EXPLAIN"):

                        rows = await cursor.fetchall()
                        # 获取列名
                        columns = [desc[0] for desc in cursor.description] if cursor.description else []

                        return {
                            "columns": columns,
                            "rows": rows if rows else [],
                            "query": sql,
                            "database": database,
                            "row_count": len(rows)
                        }
                    else:
                        # INSERT, UPDATE, DELETE 等操作
                        affected_rows = cursor.rowcount
                        return {
                            "columns": ["affected_rows"],
                            "rows": [[affected_rows]],
                            "query": sql,
                            "database": database,
                            "message": f"影响了 {affected_rows} 行"
                        }

    def confirm_execution(self, state: TextToSQLState) -> TextToSQLState:
        """
        用户确认执行

        Args:
            state: 当前状态

        Returns:
            更新后的状态
        """
        state["user_confirmed"] = True
        return state

    async def test_connection(self, database: Optional[str] = None) -> Dict[str, Any]:
        """
        测试数据库连接

        Args:
            database: 数据库名，可选

        Returns:
            测试结果
        """
        try:
            import aiomysql
        except ImportError:
            return {
                "success": False,
                "error": "需要安装 aiomysql 库: pip install aiomysql"
            }

        try:
            config = {**self.mysql_config}
            if database:
                config["db"] = database

            async with aiomysql.create_pool(
                host=config["host"],
                port=config["port"],
                user=config["user"],
                password=config["password"],
                db=config.get("db"),
                charset=config.get("charset", "utf8mb4"),
                minsize=1,
                maxsize=1
            ) as pool:
                async with pool.acquire() as conn:
                    async with conn.cursor() as cursor:
                        if database:
                            await cursor.execute("SELECT DATABASE()")
                            result = await cursor.fetchone()
                            return {
                                "success": True,
                                "database": result[0] if result else database,
                                "host": config["host"],
                                "port": config["port"]
                            }
                        else:
                            await cursor.execute("SELECT VERSION()")
                            result = await cursor.fetchone()
                            return {
                                "success": True,
                                "version": result[0] if result else "Unknown",
                                "host": config["host"],
                                "port": config["port"]
                            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    async def get_databases(self) -> List[str]:
        """
        获取所有数据库列表

        Returns:
            数据库名列表
        """
        try:
            import aiomysql
        except ImportError:
            raise ImportError("需要安装 aiomysql 库: pip install aiomysql")

        config = self.mysql_config

        async with aiomysql.create_pool(
            host=config["host"],
            port=config["port"],
            user=config["user"],
            password=config["password"],
            charset=config.get("charset", "utf8mb4"),
            minsize=1,
            maxsize=1
        ) as pool:
            async with pool.acquire() as conn:
                async with conn.cursor() as cursor:
                    await cursor.execute("SHOW DATABASES")
                    result = await cursor.fetchall()
                    return [row[0] for row in result if row[0] not in ['information_schema', 'mysql', 'performance_schema', 'sys']]

    async def get_tables(self, database: str) -> List[Dict[str, str]]:
        """
        获取数据库中的所有表

        Args:
            database: 数据库名

        Returns:
            表信息列表
        """
        try:
            import aiomysql
        except ImportError:
            raise ImportError("需要安装 aiomysql 库: pip install aiomysql")

        config = {**self.mysql_config, "db": database}

        async with aiomysql.create_pool(
            host=config["host"],
            port=config["port"],
            user=config["user"],
            password=config["password"],
            db=database,
            charset=config.get("charset", "utf8mb4"),
            minsize=1,
            maxsize=1
        ) as pool:
            async with pool.acquire() as conn:
                async with conn.cursor() as cursor:
                    await cursor.execute("SHOW TABLES")
                    result = await cursor.fetchall()
                    tables = []
                    for row in result:
                        table_name = row[0]
                        # 获取表注释
                        await cursor.execute(f"""
                            SELECT TABLE_COMMENT
                            FROM information_schema.TABLES
                            WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
                        """, (database, table_name))
                        comment_row = await cursor.fetchone()
                        tables.append({
                            "name": table_name,
                            "comment": comment_row[0] if comment_row else ""
                        })
                    return tables

    async def get_table_schema(self, database: str, table_name: str) -> List[Dict[str, Any]]:
        """
        获取表结构

        Args:
            database: 数据库名
            table_name: 表名

        Returns:
            列信息列表
        """
        try:
            import aiomysql
        except ImportError:
            raise ImportError("需要安装 aiomysql 库: pip install aiomysql")

        config = {**self.mysql_config, "db": database}

        async with aiomysql.create_pool(
            host=config["host"],
            port=config["port"],
            user=config["user"],
            password=config["password"],
            db=database,
            charset=config.get("charset", "utf8mb4"),
            minsize=1,
            maxsize=1
        ) as pool:
            async with pool.acquire() as conn:
                async with conn.cursor() as cursor:
                    await cursor.execute("""
                        SELECT
                            COLUMN_NAME,
                            DATA_TYPE,
                            IS_NULLABLE,
                            COLUMN_KEY,
                            COLUMN_DEFAULT,
                            COLUMN_COMMENT,
                            EXTRA
                        FROM information_schema.COLUMNS
                        WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
                        ORDER BY ORDINAL_POSITION
                    """, (database, table_name))
                    rows = await cursor.fetchall()
                    columns = [desc[0] for desc in cursor.description] if cursor.description else []

                    return [
                        {
                            "name": row[0],
                            "type": row[1],
                            "nullable": row[2],
                            "key": row[3],
                            "default_value": row[4],
                            "comment": row[5],
                            "extra": row[6]
                        }
                        for row in rows
                    ]
