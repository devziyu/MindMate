"""
智能体共享类型定义
"""
from typing import Dict, Any, Optional, List, TypedDict
from pydantic import BaseModel, Field
from datetime import datetime


# ==================== TypedDict 类型 (用于 LangGraph 状态) ====================

class TestingState(TypedDict):
    """测试状态"""
    operation: str
    target_path: str
    test_type: str
    options: Dict[str, Any]
    results: List[Dict[str, Any]]
    start_time: str
    end_time: Optional[str]
    status: str
    error: Optional[str]


class LoadTestResult(TypedDict):
    """负载测试结果"""
    test_name: str
    concurrent_users: int
    total_requests: int
    successful_requests: int
    failed_requests: int
    avg_response_time: float
    min_response_time: float
    max_response_time: float
    requests_per_second: float
    error_rate: float
    duration: float


class E2ETestResult(TypedDict):
    """E2E测试结果"""
    scenario_name: str
    status: str
    steps_completed: int
    total_steps: int
    duration: float
    screenshots: List[str]
    error_message: Optional[str]


class TestResult(TypedDict):
    """测试结果"""
    test_name: str
    status: str
    duration: float
    error_message: Optional[str]


class TestSuiteResult(TypedDict):
    """测试套件结果"""
    suite_name: str
    total_tests: int
    passed: int
    failed: int
    skipped: int
    errors: int
    duration: float
    results: List[TestResult]
    coverage_percent: Optional[float]


class VersionControlState(TypedDict):
    """版本控制状态"""
    operation: str
    target_path: str
    options: Dict[str, Any]
    results: List[Dict[str, Any]]
    start_time: str
    end_time: Optional[str]
    status: str
    error: Optional[str]


class GitCommitResult(TypedDict):
    """Git提交结果"""
    hash: str
    short_hash: str
    author: str
    date: str
    message: str
    files_changed: List[str]
    branch: str


class GitBranchResult(TypedDict):
    """Git分支信息"""
    name: str
    is_current: bool
    is_remote: bool
    commit_hash: str
    tracking: Optional[str]


class GitConflictResult(TypedDict):
    """Git冲突结果"""
    file_path: str
    conflicts_resolved: int
    conflicts_remaining: int
    resolution_method: str
    status: str


class ChangelogEntry(TypedDict):
    """变更日志条目"""
    version: str
    date: str
    changes: List[str]
    type: str


class ReleaseInfo(TypedDict):
    """发布信息"""
    version: str
    tag_name: str
    branch: str
    commit_hash: str
    release_date: str
    notes: str
    assets: List[Dict[str, Any]]


# ==================== 数据库管理类型 ====================

class DatabaseManagerState(TypedDict):
    """数据库管理器状态"""
    operation: str  # optimize, migration, backup, restore
    query: Optional[str]
    migration_config: Optional[Dict[str, Any]]
    backup_config: Optional[Dict[str, Any]]
    result: Optional[Dict[str, Any]]
    status: str
    error: Optional[str]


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


# ==================== 翻译助手类型 ====================

class TranslatorState(TypedDict):
    """翻译助手状态"""
    operation: str  # translate, plagiarism, readability
    text: str
    options: Dict[str, Any]
    result: Optional[Dict[str, Any]]
    status: str
    error: Optional[str]


class TranslationResult(TypedDict):
    """翻译结果"""
    source_text: str
    target_text: str
    source_lang: str
    target_lang: str
    confidence: float


class PlagiarismMatch(TypedDict):
    """查重匹配结果"""
    text: str
    similarity: float
    source: str


class PlagiarismResult(TypedDict):
    """查重检测结果"""
    original_text: str
    total_similarity: float
    matches: List[PlagiarismMatch]
    is_unique: bool


class ReadabilityScore(TypedDict):
    """可读性评分"""
    flesch_score: float
    flesch_grade: str
    avg_sentence_length: float
    avg_syllables_per_word: float
    difficulty: str  # easy, moderate, difficult


# ==================== 文本分析器类型 ====================

class TextAnalyzerState(TypedDict):
    """文本分析器状态"""
    operation: str  # summarize, keywords, sentiment, classify
    text: str
    options: Dict[str, Any]
    result: Optional[Dict[str, Any]]
    status: str
    error: Optional[str]


class TextSummaryResult(TypedDict):
    """摘要结果"""
    summary: str
    original_length: int
    summary_length: int
    compression_ratio: float


class KeywordResult(TypedDict):
    """关键词提取结果"""
    word: str
    score: float
    count: int


class SentimentResult(TypedDict):
    """情感分析结果"""
    label: str  # positive, negative, neutral
    score: float
    confidence: float


class ClassificationResult(TypedDict):
    """文本分类结果"""
    category: str
    confidence: float
    categories: List[Dict[str, Any]]  # 所有类别的概率


# ==================== 数据种子类型 ====================

class DataSeederState(TypedDict):
    """数据种子器状态"""
    operation: str  # generate, insert, compare
    table_config: Optional[Dict[str, Any]]
    seed_config: Optional[Dict[str, Any]]
    comparison_config: Optional[Dict[str, Any]]
    result: Optional[Dict[str, Any]]
    status: str
    error: Optional[str]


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


# ==================== Pydantic 模型 ====================


class AgentInput(BaseModel):
    """智能体输入基类"""
    target: Optional[str] = Field(None, description="目标路径或内容")
    options: Optional[Dict[str, Any]] = Field(default_factory=dict, description="附加选项")


class AgentOutput(BaseModel):
    """智能体输出基类"""
    status: str = Field(..., description="执行状态: success, error, partial")
    message: str = Field(..., description="执行结果消息")
    data: Optional[Dict[str, Any]] = Field(None, description="返回数据")
    error: Optional[str] = Field(None, description="错误信息")
    execution_time: Optional[float] = Field(None, description="执行时间(秒)")


class FileInfo(BaseModel):
    """文件信息"""
    path: str
    name: str
    size: int
    extension: str
    is_file: bool
    is_dir: bool
    modified: Optional[float] = None


class TextAnalysisResult(BaseModel):
    """文本分析结果"""
    summary: str
    keywords: List[tuple[str, int]]
    category: str
    stats: Dict[str, int]
    language: str


class ProcessResult(BaseModel):
    """处理结果"""
    success: bool
    processed_count: int
    failed_count: int
    errors: List[str] = Field(default_factory=list)
    details: List[Dict[str, Any]] = Field(default_factory=list)


class BatchInput(BaseModel):
    """批量输入"""
    items: List[AgentInput]
    parallel: bool = Field(True, description="是否并行处理")
    max_workers: int = Field(5, description="最大并发数")


class ValidationResult(BaseModel):
    """验证结果"""
    valid: bool
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class Task(BaseModel):
    """任务定义"""
    task_id: str
    name: str
    description: Optional[str] = None
    status: str = "pending"  # pending, in_progress, completed, failed
    created_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class WorkflowState(BaseModel):
    """工作流状态"""
    workflow_id: str
    current_step: str
    status: str = "running"
    steps: List[str] = Field(default_factory=list)
    results: Dict[str, Any] = Field(default_factory=dict)
    errors: List[str] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
