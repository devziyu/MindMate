"""
Web助手智能体

统一的Web交互工具，支持网页抓取、API调用、链接检查、RSS订阅和页面监控。
"""
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import logging
import feedparser

from langgraph.graph import StateGraph, END

from agents.core.base import BaseAgent, AgentType, workflow_node

logger = logging.getLogger(__name__)


class WebAssistantAgent(BaseAgent):
    """
    Web助手智能体

    支持的操作：
    - scrape: 网页抓取
    - api_call: API调用
    - check_links: 链接检查
    - rss_feed: RSS订阅
    - monitor: 页面监控
    """

    def __init__(
        self,
        agent_id: str = "web_assistant",
        name: str = "Web助手",
        description: str = "统一的Web交互工具，支持多种Web操作"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM,
            version="2.0.0"
        )

    def build_graph(self) -> StateGraph:
        """构建Web助手工作流"""
        workflow = StateGraph(dict)

        workflow.add_node("validate_input", self._validate_input)
        workflow.add_node("execute_operation", self._execute_operation)
        workflow.add_node("format_output", self._format_output)

        workflow.set_entry_point("validate_input")
        workflow.add_edge("validate_input", "execute_operation")
        workflow.add_edge("execute_operation", "format_output")
        workflow.add_edge("format_output", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        return {
            "operation": "",
            "url": "",
            "urls": [],
            "data": {},
            "options": {},
            "results": [],
            "errors": [],
            "timestamp": datetime.now().isoformat()
        }

    @workflow_node("validate_input")
    async def _validate_input(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """验证输入参数"""
        operation = state.get("operation", "")

        if not operation:
            state["errors"].append("No operation specified")
            state["status"] = "error"
            return state

        valid_operations = ["scrape", "api_call", "check_links", "rss_feed", "monitor"]
        if operation not in valid_operations:
            state["errors"].append(f"Invalid operation: {operation}")
            state["status"] = "error"
            return state

        # 根据操作类型验证必需参数
        if operation in ["scrape", "api_call", "rss_feed", "monitor"]:
            if not state.get("url"):
                state["errors"].append(f"URL is required for {operation}")
                state["status"] = "error"
                return state
        elif operation == "check_links":
            urls = state.get("urls", [])
            if not urls:
                state["errors"].append("URLs list is required for check_links")
                state["status"] = "error"
                return state

        state["status"] = "validated"
        return state

    @workflow_node("execute_operation")
    async def _execute_operation(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """执行指定操作"""
        operation = state.get("operation", "")

        try:
            if operation == "scrape":
                result = await self._scrape_webpage(state)
            elif operation == "api_call":
                result = await self._call_api(state)
            elif operation == "check_links":
                result = await self._check_links(state)
            elif operation == "rss_feed":
                result = await self._fetch_rss(state)
            elif operation == "monitor":
                result = await self._monitor_page(state)
            else:
                raise ValueError(f"Unknown operation: {operation}")

            state["results"] = [result]
            state["status"] = "completed"

        except Exception as e:
            state["errors"].append(str(e))
            state["status"] = "error"
            logger.error(f"Error executing {operation}: {e}")

        return state

    async def _scrape_webpage(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """抓取网页内容"""
        url = state["url"]
        options = state.get("options", {})

        try:
            import aiohttp

            async with aiohttp.ClientSession() as session:
                headers = options.get("headers", {})
                async with session.get(url, headers=headers) as response:
                    if response.status != 200:
                        return {
                            "operation": "scrape",
                            "url": url,
                            "success": False,
                            "error": f"HTTP {response.status}",
                            "timestamp": datetime.now().isoformat()
                        }

                    html_content = await response.text()

            soup = BeautifulSoup(html_content, 'html.parser')

            extracted = {
                "url": url,
                "title": soup.title.string if soup.title else "",
                "text": soup.get_text(separator="\n", strip=True),
                "links": [],
                "images": [],
                "meta": {}
            }

            # 提取链接
            if options.get("extract_links", True):
                for link in soup.find_all('a', href=True):
                    href = link['href']
                    full_url = urljoin(url, href)
                    extracted["links"].append({
                        "url": full_url,
                        "text": link.get_text(strip=True),
                        "title": link.get('title', '')
                    })

            # 提取图片
            if options.get("extract_images", True):
                for img in soup.find_all('img'):
                    src = img.get('src') or img.get('data-src')
                    if src:
                        full_url = urljoin(url, src)
                        extracted["images"].append({
                            "url": full_url,
                            "alt": img.get('alt', ''),
                            "title": img.get('title', '')
                        })

            # 提取meta信息
            for meta_tag in soup.find_all('meta'):
                name = meta_tag.get('name') or meta_tag.get('property')
                content = meta_tag.get('content')
                if name and content:
                    extracted["meta"][name] = content

            # 使用自定义选择器
            selectors = options.get("selectors", {})
            if selectors:
                for key, selector in selectors.items():
                    try:
                        elements = soup.select(selector)
                        if elements:
                            extracted[key] = [elem.get_text(strip=True) for elem in elements]
                    except Exception as e:
                        logger.warning(f"Selector '{key}' failed: {e}")

            return {
                "operation": "scrape",
                "success": True,
                "extracted_data": extracted,
                "timestamp": datetime.now().isoformat()
            }

        except ImportError:
            return {
                "operation": "scrape",
                "url": url,
                "success": False,
                "error": "aiohttp not installed",
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            return {
                "operation": "scrape",
                "url": url,
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

    async def _call_api(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """调用API"""
        url = state["url"]
        data = state.get("data", {})
        options = state.get("options", {})

        method = options.get("method", "GET").upper()
        headers = options.get("headers", {"Content-Type": "application/json"})
        params = options.get("params", {})
        timeout = options.get("timeout", 30)

        try:
            import aiohttp

            async with aiohttp.ClientSession() as session:
                kwargs = {
                    "headers": headers,
                    "params": params,
                    "timeout": aiohttp.ClientTimeout(total=timeout)
                }

                if method in ["POST", "PUT", "PATCH"]:
                    kwargs["json"] = data

                async with session.request(method, url, **kwargs) as response:
                    response_data = {
                        "status": response.status,
                        "headers": dict(response.headers)
                    }

                    try:
                        if response.content_type == "application/json":
                            response_data["data"] = await response.json()
                        else:
                            response_data["data"] = await response.text()
                    except:
                        response_data["data"] = None

                    return {
                        "operation": "api_call",
                        "success": response.status < 400,
                        "url": url,
                        "method": method,
                        "response": response_data,
                        "timestamp": datetime.now().isoformat()
                    }

        except ImportError:
            return {
                "operation": "api_call",
                "url": url,
                "success": False,
                "error": "aiohttp not installed",
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            return {
                "operation": "api_call",
                "url": url,
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

    async def _check_links(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """检查链接状态"""
        urls = state.get("urls", [])
        options = state.get("options", {})
        timeout = options.get("timeout", 10)
        concurrent = options.get("concurrent", 5)

        async def check_single_url(session, url):
            try:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=timeout)) as response:
                    return {
                        "url": url,
                        "status": response.status,
                        "success": response.status < 400,
                        "redirect": str(response.url) if str(response.url) != url else None
                    }
            except Exception as e:
                return {
                    "url": url,
                    "status": 0,
                    "success": False,
                    "error": str(e)
                }

        try:
            import aiohttp

            results = []
            async with aiohttp.ClientSession() as session:
                # 分批处理
                for i in range(0, len(urls), concurrent):
                    batch = urls[i:i + concurrent]
                    tasks = [check_single_url(session, url) for url in batch]
                    batch_results = await asyncio.gather(*tasks)
                    results.extend(batch_results)

            return {
                "operation": "check_links",
                "success": True,
                "total_links": len(urls),
                "valid_links": sum(1 for r in results if r["success"]),
                "broken_links": sum(1 for r in results if not r["success"]),
                "results": results,
                "timestamp": datetime.now().isoformat()
            }

        except ImportError:
            return {
                "operation": "check_links",
                "success": False,
                "error": "aiohttp not installed",
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            return {
                "operation": "check_links",
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

    async def _fetch_rss(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """获取RSS订阅"""
        url = state["url"]
        options = state.get("options", {})
        max_items = options.get("max_items", 20)

        try:
            feed = feedparser.parse(url)

            if feed.bozo:
                return {
                    "operation": "rss_feed",
                    "url": url,
                    "success": False,
                    "error": "Invalid RSS feed",
                    "timestamp": datetime.now().isoformat()
                }

            entries = []
            for entry in feed.entries[:max_items]:
                entry_data = {
                    "title": entry.get("title", ""),
                    "link": entry.get("link", ""),
                    "published": entry.get("published", ""),
                    "summary": entry.get("summary", ""),
                    "author": entry.get("author", "")
                }

                # 提取enclosure（如音频、视频）
                if hasattr(entry, 'enclosures') and entry.enclosures:
                    entry_data["enclosures"] = [
                        {"url": e.get("href", ""), "type": e.get("type", "")}
                        for e in entry.enclosures
                    ]

                entries.append(entry_data)

            return {
                "operation": "rss_feed",
                "success": True,
                "url": url,
                "feed_title": feed.feed.get("title", ""),
                "feed_description": feed.feed.get("description", ""),
                "total_entries": len(feed.entries),
                "entries": entries,
                "timestamp": datetime.now().isoformat()
            }

        except Exception as e:
            return {
                "operation": "rss_feed",
                "url": url,
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

    async def _monitor_page(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """监控页面变化"""
        url = state["url"]
        options = state.get("options", {})

        try:
            import aiohttp
            import hashlib

            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status != 200:
                        return {
                            "operation": "monitor",
                            "url": url,
                            "success": False,
                            "error": f"HTTP {response.status}",
                            "timestamp": datetime.now().isoformat()
                        }

                    content = await response.text()

            # 计算内容哈希
            content_hash = hashlib.md5(content.encode()).hexdigest()

            soup = BeautifulSoup(content, 'html.parser')

            return {
                "operation": "monitor",
                "success": True,
                "url": url,
                "content_hash": content_hash,
                "title": soup.title.string if soup.title else "",
                "last_checked": datetime.now().isoformat(),
                "status_code": response.status
            }

        except ImportError:
            return {
                "operation": "monitor",
                "url": url,
                "success": False,
                "error": "aiohttp not installed",
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            return {
                "operation": "monitor",
                "url": url,
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

    @workflow_node("format_output")
    async def _format_output(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """格式化输出"""
        result = {
            "success": len(state["errors"]) == 0,
            "operation": state.get("operation", ""),
            "results": state.get("results", []),
            "errors": state["errors"],
            "timestamp": datetime.now().isoformat(),
            "metadata": {
                "agent_id": self.agent_id,
                "agent_version": self.version
            }
        }

        return result

    async def execute_operation(
        self,
        operation: str,
        url: str = "",
        urls: List[str] = None,
        data: Dict = None,
        options: Dict = None
    ) -> Dict[str, Any]:
        """执行指定操作"""
        input_data = {
            "operation": operation,
            "url": url,
            "urls": urls or [],
            "data": data or {},
            "options": options or {}
        }

        print("=" * 50)
        print(f"{self.name} - {operation}")
        print("=" * 50)

        if url:
            print(f"URL: {url}")
        if urls:
            print(f"URLs: {len(urls)}")

        print("-" * 50)

        result = await self.execute(input_data)

        return result
