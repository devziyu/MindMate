"""
系统监控器智能体

合并了进程监控、资源监控和性能分析功能。
提供统一的系统监控接口。
"""
from .agent import SystemMonitorAgent

__all__ = ["SystemMonitorAgent"]
