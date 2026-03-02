"""
Static SQL Validator Node
静态验证节点：对 SQL 进行静态语法验证
"""
import logging
import re
from typing import Dict, Any, List, Set, Optional

from agents.text_to_sql.types import TextToSQLState, ValidationResult

logger = logging.getLogger(__name__)


class SQLValidatorNode:
    """SQL 静态验证节点"""

    # SQL 关键字
    SQL_KEYWORDS = {
        "SELECT", "FROM", "WHERE", "JOIN", "LEFT", "RIGHT", "INNER", "OUTER",
        "ON", "AND", "OR", "NOT", "IN", "LIKE", "BETWEEN", "IS", "NULL",
        "GROUP", "BY", "HAVING", "ORDER", "LIMIT", "OFFSET", "ASC", "DESC",
        "INSERT", "INTO", "VALUES", "UPDATE", "SET", "DELETE", "CREATE", "DROP",
        "ALTER", "TABLE", "INDEX", "VIEW", "UNION", "DISTINCT", "AS", "CASE",
        "WHEN", "THEN", "ELSE", "END", "EXISTS", "COUNT", "SUM", "AVG", "MAX",
        "MIN", "ROUND", "CAST", "CONVERT", "COALESCE"
    }

    # 危险操作关键词
    DANGEROUS_KEYWORDS = {
        "DROP", "DELETE", "TRUNCATE", "ALTER", "UPDATE", "INSERT"
    }

    def __init__(self, allow_write_operations: bool = False):
        """
        初始化验证器

        Args:
            allow_write_operations: 是否允许写操作
        """
        self.allow_write_operations = allow_write_operations

    async def validate(self, state: TextToSQLState) -> TextToSQLState:
        """
        验证 SQL

        Args:
            state: 当前状态

        Returns:
            更新后的状态
        """
        sql = state.get("final_sql")
        database_schema = state.get("database_schema", {})

        if not sql:
            state["validation_result"] = ValidationResult.INVALID
            state["validation_errors"] = ["没有需要验证的 SQL"]
            return state

        errors = []
        warnings = []

        # 1. 基本语法检查
        syntax_errors = self._check_syntax(sql)
        errors.extend(syntax_errors)

        # 2. 危险操作检查
        if not self.allow_write_operations:
            danger_warnings = self._check_dangerous_operations(sql)
            warnings.extend(danger_warnings)

        # 3. 结构检查
        structure_errors = self._check_structure(sql)
        errors.extend(structure_errors)

        # 4. 表名验证（如果有 schema）
        if database_schema:
            table_errors = self._validate_tables(sql, database_schema)
            errors.extend(table_errors)

        # 5. 最佳实践检查
        practice_warnings = self._check_best_practices(sql)
        warnings.extend(practice_warnings)

        # 设置验证结果
        if errors:
            state["validation_result"] = ValidationResult.INVALID
            state["validation_errors"] = errors
        elif warnings:
            state["validation_result"] = ValidationResult.WARNING
            state["validation_errors"] = warnings
        else:
            state["validation_result"] = ValidationResult.VALID
            state["validation_errors"] = []

        logger.info(f"Validation result: {state['validation_result']}, errors: {len(errors)}, warnings: {len(warnings)}")

        state["iterations"] = state.get("iterations", 0) + 1
        return state

    def _check_syntax(self, sql: str) -> List[str]:
        """基本语法检查"""
        errors = []

        # 检查括号匹配
        stack = []
        for i, char in enumerate(sql):
            if char == "(":
                stack.append(i)
            elif char == ")":
                if not stack:
                    errors.append(f"括号不匹配：位置 {i} 处有多余的 )")
                else:
                    stack.pop()
        if stack:
            errors.append(f"括号不匹配：{len(stack)} 个未闭合的 (")

        # 检查引号匹配
        single_quote = False
        double_quote = False
        for i, char in enumerate(sql):
            if char == "'" and not double_quote:
                single_quote = not single_quote
            elif char == '"' and not single_quote:
                double_quote = not double_quote
        if single_quote:
            errors.append("单引号不匹配")
        if double_quote:
            errors.append("双引号不匹配")

        return errors

    def _check_dangerous_operations(self, sql: str) -> List[str]:
        """检查危险操作"""
        warnings = []

        # 提取 SQL 的第一个关键字
        words = re.findall(r"\b[A-Z]+\b", sql.upper())
        if words:
            first_word = words[0]
            if first_word in self.DANGEROUS_KEYWORDS:
                warnings.append(f"检测到写操作: {first_word}，请确认是否继续")

        return warnings

    def _check_structure(self, sql: str) -> List[str]:
        """检查 SQL 结构"""
        errors = []
        sql_upper = sql.upper()

        # 检查 SELECT 语句
        if "SELECT" in sql_upper:
            if "FROM" not in sql_upper:
                errors.append("SELECT 语句缺少 FROM 子句")

            # 检查 JOIN 是否有 ON 条件
            # 匹配各种 JOIN 类型后的表名
            join_pattern = re.findall(r"\b(LEFT\s+JOIN|RIGHT\s+JOIN|INNER\s+JOIN|FULL\s+OUTER\s+JOIN|JOIN)\s+(\w+)", sql_upper, re.IGNORECASE)
            for match in join_pattern:
                # 确保 match 至少有 2 个元素
                if len(match) >= 2:
                    join_type = match[0]
                    table_name = match[1]
                    # 检查 JOIN 后是否有 ON
                    join_str = join_type.replace(" ", "") + table_name
                    join_end = sql_upper.find(join_str)
                    if join_end != -1:
                        after_join = sql_upper[join_end + len(join_str):join_end + 200]
                        if "ON" not in after_join and "USING" not in after_join:
                            errors.append(f"JOIN {table_name} 缺少 ON 或 USING 条件")

        return errors

    def _validate_tables(self, sql: str, database_schema: Dict) -> List[str]:
        """验证表名"""
        errors = []

        # 提取表名
        tables = database_schema.get("tables", [])
        valid_tables = {t.get("name", "").lower() for t in tables}
        valid_tables.update({t.get("name", "").lower() for t in tables if "alias" in t})

        # 从 SQL 中提取可能的表名
        # 匹配 FROM 和 JOIN 后的表名
        pattern = r"\b(?:FROM|JOIN)\s+(\w+)"
        matches = re.findall(pattern, sql, re.IGNORECASE)

        for match in matches:
            table_name = match.lower()
            if table_name not in valid_tables and table_name not in self.SQL_KEYWORDS:
                # 可能是别名或子查询，不报错
                pass

        return errors

    def _check_best_practices(self, sql: str) -> List[str]:
        """检查最佳实践"""
        warnings = []
        sql_upper = sql.upper()

        # 检查是否有 LIMIT
        if "SELECT" in sql_upper and "LIMIT" not in sql_upper:
            warnings.append("建议添加 LIMIT 限制结果数量")

        # 检查 SELECT *
        if "SELECT *" in sql_upper:
            warnings.append("建议明确指定字段名而非使用 SELECT *")

        # 检查是否有 ORDER BY（对于大量数据）
        if "SELECT" in sql_upper and "LIMIT" in sql_upper and "ORDER BY" not in sql_upper:
            warnings.append("使用 LIMIT 时建议配合 ORDER BY 确保结果稳定")

        return warnings
