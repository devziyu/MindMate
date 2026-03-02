"""
新闻分析节点
"""
import asyncio
from datetime import datetime

from agents.economy_news.types import EconomyNewsState, AnalysisResult
from services.llm import llm_client
from config.settings import settings


async def analyze_all_news_node(state: EconomyNewsState) -> EconomyNewsState:
    """分析所有抓取的新闻（异步并发）"""
    raw_news = state.get("raw_news", [])[:50]
    analyses = []
    completed = 0
    total = len(raw_news)

    semaphore = asyncio.Semaphore(5)

    async def wrapper_analyze_news(news, index):
        nonlocal completed
        async with semaphore:
            try:
                result = await llm_client.analyze_news(
                    title=news["title"],
                    description=news.get("description") or news["summary"]
                )
                analysis: AnalysisResult = {
                    "title": news["title"],
                    "url": news["url"],
                    "summary": result.get("summary", news["summary"]),
                    "category": result.get("category", "其他"),
                    "key_points": result.get("key_points", [news["title"]]),
                    "sentiment": result.get("sentiment", "中性"),
                    "importance": result.get("importance", 2),
                    "time": news["time"]
                }
                completed += 1
                print(f"[{completed}/{total}] {news['title'][:30]}...")
                return analysis
            except Exception as e:
                completed += 1
                print(f"[{completed}/{total}] 分析失败: {str(e)}")
                return None

    tasks = [wrapper_analyze_news(news, i) for i, news in enumerate(raw_news)]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    for r in results:
        if r and not isinstance(r, Exception):
            analyses.append(r)

    state["analyses"] = analyses
    return state


async def generate_summary_node(state: EconomyNewsState) -> EconomyNewsState:
    """生成整体摘要和热点话题"""
    analyses = state.get("analyses", [])

    if not analyses:
        state["report_data"] = {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "total_count": 0,
            "analyses": [],
            "summary": "未获取到新闻数据。",
            "key_topics": []
        }
        return state

    print("正在生成整体摘要...")

    try:
        summary_result = await llm_client.generate_summary(analyses)
        state["report_data"] = {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "total_count": len(analyses),
            "analyses": analyses,
            "summary": summary_result.get("summary", ""),
            "key_topics": summary_result.get("key_topics", [])
        }
    except Exception as e:
        print(f"生成摘要失败: {str(e)}")
        state["report_data"] = {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "total_count": len(analyses),
            "analyses": analyses,
            "summary": f"今日共收集 {len(analyses)} 条经济新闻。",
            "key_topics": ["经济", "政策", "市场", "发展"]
        }

    return state
