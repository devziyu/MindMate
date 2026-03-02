from typing import List, Dict, Any, Optional, TypedDict
from datetime import datetime


class NewsItem(TypedDict):
    """单条新闻数据结构"""
    title: str
    url: str
    summary: str
    time: str
    description: Optional[str]
    image: Optional[str]


class AnalysisResult(TypedDict):
    """单条新闻分析结果"""
    title: str
    url: str
    summary: str
    category: str
    key_points: List[str]
    sentiment: str
    importance: int
    time: str


class ReportData(TypedDict):
    """报告数据结构"""
    date: str
    total_count: int
    analyses: List[AnalysisResult]
    summary: str
    key_topics: List[str]


class EconomyNewsState(TypedDict):
    """经济新闻智能体状态"""
    # 配置参数
    page_count: int
    output_path: str

    # 原始数据
    raw_news: List[NewsItem]

    # 处理状态
    current_page: int
    fetch_error: Optional[str]

    # 分析结果
    analyses: List[AnalysisResult]
    report_data: Optional[ReportData]

    # 输出
    html_output: Optional[str]
    output_file: Optional[str]

    # 元数据
    start_time: str
    end_time: Optional[str]
    status: str
