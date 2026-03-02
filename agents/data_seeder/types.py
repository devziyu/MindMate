"""
数据种子器类型定义
"""
from typing import Dict, Any, List, Optional, TypedDict


class SeedRecord(TypedDict):
    """种子数据记录"""
    table: str
    data: Dict[str, Any]
    metadata: Optional[Dict[str, Any]]


class SeedResult(TypedDict):
    """数据生成结果"""
    operation: str  # generate, insert
    table: str
    records_generated: int
    records_inserted: int
    duration: float


class SchemaDifference(TypedDict):
    """结构差异"""
    table: str
    type: str  # added, removed, modified
    details: str


class SchemaComparisonResult(TypedDict):
    """结构比较结果"""
    source: str
    target: str
    is_identical: bool
    differences: List[SchemaDifference]
    summary: str


class DataSeederState(TypedDict):
    """数据种子器状态"""
    operation: str  # generate, insert, compare
    table_config: Optional[Dict[str, Any]]
    seed_config: Optional[Dict[str, Any]]
    comparison_config: Optional[Dict[str, Any]]
    result: Optional[Dict[str, Any]]
    status: str
    error: Optional[str]
