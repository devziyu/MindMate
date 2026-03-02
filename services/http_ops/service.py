"""
HTTP操作服务
提供统一的HTTP请求接口
"""
import asyncio
from typing import Optional, Dict, Any, Union
import aiohttp
from urllib.parse import urljoin, urlparse


class HTTPOpsService:
    """HTTP操作服务"""

    def __init__(self, timeout: int = 30, default_headers: Optional[Dict[str, str]] = None):
        self.timeout = aiohttp.ClientTimeout(total=timeout)
        self.default_headers = default_headers or {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        self._session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        """获取或创建session"""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=self.timeout,
                headers=self.default_headers
            )
        return self._session

    async def close(self):
        """关闭session"""
        if self._session and not self._session.closed:
            await self._session.close()

    async def get(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None
    ) -> Dict[str, Any]:
        """GET请求"""
        session = await self._get_session()
        req_timeout = aiohttp.ClientTimeout(total=timeout) if timeout else self.timeout

        async with session.get(url, params=params, headers=headers, timeout=req_timeout) as response:
            return {
                "status": response.status,
                "headers": dict(response.headers),
                "url": str(response.url),
                "text": await response.text(),
                "json": None,
                "ok": response.ok
            }

    async def post(
        self,
        url: str,
        data: Optional[Union[Dict[str, Any], str, bytes]] = None,
        json: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None
    ) -> Dict[str, Any]:
        """POST请求"""
        session = await self._get_session()
        req_timeout = aiohttp.ClientTimeout(total=timeout) if timeout else self.timeout

        async with session.post(url, data=data, json=json, headers=headers, timeout=req_timeout) as response:
            result = {
                "status": response.status,
                "headers": dict(response.headers),
                "url": str(response.url),
                "text": await response.text(),
                "ok": response.ok
            }
            try:
                result["json"] = await response.json()
            except:
                result["json"] = None
            return result

    async def put(
        self,
        url: str,
        data: Optional[Union[Dict[str, Any], str, bytes]] = None,
        json: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """PUT请求"""
        session = await self._get_session()
        async with session.put(url, data=data, json=json, headers=headers, timeout=self.timeout) as response:
            return {
                "status": response.status,
                "headers": dict(response.headers),
                "url": str(response.url),
                "text": await response.text(),
                "ok": response.ok
            }

    async def delete(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """DELETE请求"""
        session = await self._get_session()
        async with session.delete(url, headers=headers, timeout=self.timeout) as response:
            return {
                "status": response.status,
                "headers": dict(response.headers),
                "url": str(response.url),
                "text": await response.text(),
                "ok": response.ok
            }

    async def download(
        self,
        url: str,
        save_path: str,
        chunk_size: int = 8192
    ) -> Dict[str, Any]:
        """下载文件"""
        session = await self._get_session()
        async with session.get(url, timeout=self.timeout) as response:
            if response.status != 200:
                return {"ok": False, "error": f"HTTP {response.status}"}

            total_size = response.headers.get("Content-Length")
            downloaded = 0

            with open(save_path, "wb") as f:
                async for chunk in response.content.iter_chunked(chunk_size):
                    f.write(chunk)
                    downloaded += len(chunk)

            return {
                "ok": True,
                "path": save_path,
                "size": downloaded,
                "total_size": int(total_size) if total_size else None
            }

    async def fetch_html(self, url: str) -> str:
        """获取HTML内容"""
        result = await self.get(url)
        return result["text"] if result["ok"] else ""

    async def fetch_json(self, url: str, params: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """获取JSON内容"""
        result = await self.get(url, params=params)
        if result["ok"]:
            return result.get("json")
        return None

    def is_valid_url(self, url: str) -> bool:
        """验证URL格式"""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except:
            return False

    def join_url(self, base: str, path: str) -> str:
        """拼接URL"""
        return urljoin(base, path)

    async def batch_get(
        self,
        urls: list[str],
        concurrency: int = 5
    ) -> list[Dict[str, Any]]:
        """批量GET请求"""
        semaphore = asyncio.Semaphore(concurrency)

        async def fetch_one(url: str) -> Dict[str, Any]:
            async with semaphore:
                return await self.get(url)

        tasks = [fetch_one(url) for url in urls]
        return await asyncio.gather(*tasks)


# 全局实例
http_ops = HTTPOpsService()
