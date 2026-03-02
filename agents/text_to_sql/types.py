"""
Text to SQL Agent Types
定义 Text to SQL 智能体的状态和数据类型
"""
from typing import Any, Dict, List, Optional, TypedDict
from enum import Enum


class DecisionType(str, Enum):
    """决策类型"""
    EXACT = "exact"      # 完全匹配，直接返回
    ADJUST = "adjust"    # 需要调整
    NEW = "new"          # 生成新 SQL


class ValidationResult(str, Enum):
    """验证结果"""
    VALID = "valid"
    INVALID = "invalid"
    WARNING = "warning"


class VisualizationType(str, Enum):
    """可视化类型"""
    TABLE = "table"
    CHART_BAR = "chart_bar"
    CHART_LINE = "chart_line"
    CHART_PIE = "chart_pie"
    SUMMARY = "summary"


class TextToSQLState(TypedDict):
    """Text to SQL 智能体状态"""
    # 输入
    user_query: str                      # 用户原始查询
    database: Optional[str]              # 目标数据库名
    database_schema: Optional[Dict]      # 数据库结构
    connection_params: Optional[Dict]    # 数据库连接参数

    # 查询处理
    rewritten_query: Optional[str]       # 重写后的查询
    similar_sqls: List[Dict]             # 相似 SQL 历史记录

    # 决策
    decision: Optional[DecisionType]     # 决策类型
    selected_sql: Optional[str]          # 选中的 SQL

    # SQL 生成
    generated_sql: Optional[str]         # 生成的 SQL
    adjusted_sql: Optional[str]          # 调整后的 SQL
    final_sql: Optional[str]             # 最终 SQL

    # 验证
    validation_result: Optional[ValidationResult]
    validation_errors: List[str]         # 验证错误列表

    # 执行
    execution_result: Optional[Dict]     # 执行结果
    execution_error: Optional[str]       # 执行错误
    row_count: int                       # 返回行数

    # 可视化
    visualization_type: VisualizationType
    visualization_data: Optional[Dict]   # 可视化数据

    # 其他
    user_confirmed: bool                 # 用户是否确认
    error: Optional[str]                 # 错误信息
    iterations: int                      # 迭代次数
    metadata: Dict[str, Any]             # 元数据


class SQLMemory(TypedDict):
    """SQL 记忆条目"""
    nl_query: str                        # 自然语言查询
    sql: str                             # SQL 语句
    embedding: Optional[List[float]]     # 向量嵌入
    usage_count: int                     # 使用次数
    success_rate: float                  # 成功率
    created_at: str                      # 创建时间
    last_used: str                       # 最后使用时间
    database_schema_hash: Optional[str]  # 数据库结构哈希


class VisualizationResult(TypedDict):
    """可视化结果"""
    type: VisualizationType
    title: str
    data: Dict[str, Any]
    chart_config: Optional[Dict]
    table_data: Optional[List[Dict]]
