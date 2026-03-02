"""
新闻抓取节点
"""
import requests
import re
import json

from agents.economy_news.types import EconomyNewsState
from config.settings import settings


async def fetch_economy_news_node(state: EconomyNewsState) -> EconomyNewsState:
    """抓取央视经济新闻节点"""
    page = state.get("current_page", 1)
    raw_news = state.get("raw_news", [])

    try:
        url = settings.cctv_economy_url_template.format(page=page)
        resp = requests.get(url, headers=settings.request_headers, timeout=settings.request_timeout)
        resp.encoding = "utf-8"

        text = resp.text
        json_str = re.search(r'\((.*)\)', text).group(1)
        data = json.loads(json_str)
        news_list = data.get("data", {}).get("list", [])

        for item in news_list:
            news_item = {
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "summary": item.get("brief", item.get("title", "")),
                "time": item.get("time", ""),
                "description": item.get("brief", ""),
                "image": item.get("img", "")
            }
            raw_news.append(news_item)

        state["raw_news"] = raw_news
        state["current_page"] = page + 1
        state["status"] = "running"

    except Exception as e:
        state["fetch_error"] = f"抓取失败: {str(e)}"
        state["status"] = "error"

    return state


def should_fetch_more(state: EconomyNewsState) -> str:
    """判断是否需要继续抓取下一页"""
    page_count = state.get("page_count", settings.default_page_count)
    current_page = state.get("current_page", 1)

    if state.get("status") == "error":
        return "done"
    if current_page > page_count:
        return "done"
    
    raw_news = state.get("raw_news", [])
    if current_page > 1 and len(raw_news) == 0:
        return "done"

    return "continue"
