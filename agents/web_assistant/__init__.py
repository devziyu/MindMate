"""
Web助手智能体

合并了网页抓取、API调用、链接检查、RSS订阅和页面监控功能。
提供统一的Web交互接口。
"""
from .agent import WebAssistantAgent

__all__ = ["WebAssistantAgent"]
