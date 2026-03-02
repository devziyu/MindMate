"""
数据库管理器类型定义
"""
from typing import Dict, Any, List, Optional, TypedDict


class QueryOptimizationResult(TypedDict):
    """查询优化结果"""
    original_query: str
    optimized_query: str
    suggestions: List[str]
    improvement_estimate: str


class MigrationStep(TypedDict):
    """迁移步骤"""
    step: int
    action: str  # add_column, drop_column, change_type, etc.
    table: str
    details: str
    sql: str


class MigrationResult(TypedDict):
    """迁移管理结果"""
    migration_name: str
    steps: List[MigrationStep]
    total_steps: int
    rollback_sql: Optional[str]


class BackupInfo(TypedDict):
    """备份信息"""
    name: str
    timestamp: str
    size: int
    tables: List[str]


class BackupResult(TypedDict):
    """备份恢复结果"""
    operation: str  # backup, restore
    status: str
    backup_file: str
    tables_processed: int
    size: int


class DatabaseManagerState(TypedDict):
    """数据库管理器状态"""
    operation: str  # optimize, migration, backup, restore
    query: Optional[str]
    migration_config: Optional[Dict[str, Any]]
    backup_config: Optional[Dict[str, Any]]
    result: Optional[Dict[str, Any]]
    status: str
    error: Optional[str]
