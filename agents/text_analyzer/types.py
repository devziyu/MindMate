"""
文本分析器类型定义
"""
from typing import Dict, Any, List, Optional, TypedDict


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


class TextAnalyzerState(TypedDict):
    """文本分析器状态"""
    operation: str  # summarize, keywords, sentiment, classify
    text: str
    options: Dict[str, Any]
    result: Optional[Dict[str, Any]]
    status: str
    error: Optional[str]
