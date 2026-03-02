"""
翻译助手类型定义
"""
from typing import Dict, Any, List, Optional, TypedDict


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


class TranslatorState(TypedDict):
    """翻译助手状态"""
    operation: str  # translate, plagiarism, readability
    text: str
    options: Dict[str, Any]
    result: Optional[Dict[str, Any]]
    status: str
    error: Optional[str]
