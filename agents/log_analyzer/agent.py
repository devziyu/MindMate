"""
日志分析器智能体

统一的日志分析工具，支持日志解析、错误检测和统计分析。
"""
import asyncio
import re
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from collections import defaultdict, Counter
import logging

from langgraph.graph import StateGraph, END

from agents.core.base import BaseAgent, AgentType

logger = logging.getLogger(__name__)


class LogAnalyzerAgent(BaseAgent):
    """
    日志分析器智能体

    支持：
    - 日志解析（多种日志格式）
    - 错误检测（错误模式匹配）
    - 统计分析（日志级别、频率、趋势）
    - 日志搜索（关键词、正则表达式）
    - 异常检测（异常模式识别）
    """

    # 支持的操作类型
    OPERATIONS = {
        "parse": "解析日志",
        "detect_errors": "检测错误",
        "analyze_statistics": "统计分析",
        "search": "搜索日志",
        "detect_anomalies": "异常检测",
        "generate_report": "生成报告"
    }

    # 常见日志格式模式
    LOG_PATTERNS = {
        "apache": r'(?P<ip>\d+\.\d+\.\d+\.\d+) - - \[(?P<timestamp>.*?)\] "(?P<method>\w+) (?P<path>.*?) .*?" (?P<status>\d+) (?P<size>\d+)',
        "nginx": r'(?P<ip>\d+\.\d+\.\d+\.\d+) - - \[(?P<timestamp>.*?)\] "(?P<method>\w+) (?P<path>.*?) .*?" (?P<status>\d+) (?P<size>\d+) ".*?" ".*?"',
        "python": r'(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d+) - (?P<name>\w+) - (?P<level>\w+) - (?P<message>.*)',
        "java": r'(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d+) \[(?P<thread>.*?)\] (?P<level>\w+)\s+(?P<logger>\w+) - (?P<message>.*)',
        "syslog": r'(?P<timestamp>\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}) (?P<host>\w+) (?P<process>\w+/\w+): (?P<message>.*)',
        "generic": r'(?P<timestamp>.*?) \[(?P<level>\w+)\] (?P<message>.*)'
    }

    # 错误模式
    ERROR_PATTERNS = [
        r'\berror\b',
        r'\bexception\b',
        r'\bfailed\b',
        r'\bfatal\b',
        r'\btimeout\b',
        r'\bconnection refused\b',
        r'\baccess denied\b',
        r'\bnull pointer\b',
        r'\bsegmentation fault\b',
        r'\bstack overflow\b',
        r'\bout of memory\b'
    ]

    def __init__(self):
        super().__init__(
            agent_id="log_analyzer",
            name="日志分析器",
            description="统一的日志分析工具，支持日志解析、错误检测和统计分析",
            agent_type=AgentType.CUSTOM,
            version="1.0.0"
        )

    def build_graph(self) -> StateGraph:
        """构建工作流图"""
        workflow = StateGraph(dict)

        workflow.add_node("validate_input", self._validate_input)
        workflow.add_node("load_logs", self._load_logs)
        workflow.add_node("execute_operation", self._execute_operation)
        workflow.add_node("finalize", self._finalize)

        workflow.set_entry_point("validate_input")
        workflow.add_edge("validate_input", "load_logs")
        workflow.add_edge("load_logs", "execute_operation")
        workflow.add_edge("execute_operation", "finalize")
        workflow.add_edge("finalize", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        """获取初始状态"""
        return {
            "success": False,
            "message": "",
            "error": None,
            "operation": None,
            "operation_data": {},
            "log_entries": [],
            "results": {},
            "statistics": {}
        }

    async def _validate_input(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """验证输入参数"""
        try:
            operation = state.get("operation")
            if not operation:
                return {**state, "error": "缺少operation参数"}

            if operation not in self.OPERATIONS:
                return {
                    **state,
                    "error": f"不支持的操作: {operation}，支持的操作: {list(self.OPERATIONS.keys())}"
                }

            operation_data = state.get("operation_data", {})
            log_source = operation_data.get("log_source") or operation_data.get("file_path")

            if not log_source:
                return {**state, "error": "缺少日志文件路径"}

            return {**state, "success": True}

        except Exception as e:
            logger.error(f"输入验证失败: {e}")
            return {**state, "error": f"输入验证失败: {str(e)}"}

    async def _load_logs(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """加载日志文件"""
        try:
            if state.get("error"):
                return state

            operation_data = state["operation_data"]
            log_source = operation_data.get("log_source") or operation_data.get("file_path")

            # 如果是文件路径
            if Path(log_source).exists():
                log_entries = await self._read_log_file(log_source, operation_data)
            else:
                # 如果是直接的日志文本
                log_entries = await self._parse_log_text(log_source, operation_data)

            state["log_entries"] = log_entries
            state["total_lines"] = len(log_entries)

            return state

        except Exception as e:
            logger.error(f"加载日志失败: {e}")
            return {**state, "error": f"加载日志失败: {str(e)}"}

    async def _execute_operation(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """执行具体操作"""
        try:
            if state.get("error"):
                return state

            operation = state["operation"]
            operation_data = state.get("operation_data", {})
            log_entries = state["log_entries"]

            # 路由到具体的处理方法
            operation_handlers = {
                "parse": self._handle_parse,
                "detect_errors": self._handle_detect_errors,
                "analyze_statistics": self._handle_analyze_statistics,
                "search": self._handle_search,
                "detect_anomalies": self._handle_detect_anomalies,
                "generate_report": self._handle_generate_report
            }

            handler = operation_handlers.get(operation)
            if not handler:
                return {**state, "error": f"未找到操作处理器: {operation}"}

            result = await handler(log_entries, operation_data)

            state["results"] = result

            return state

        except Exception as e:
            logger.error(f"执行操作失败: {e}")
            return {**state, "error": f"执行操作失败: {str(e)}"}

    async def _finalize(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """最终处理"""
        if state.get("error"):
            return state

        return {**state, "success": True}

    # ==================== 日志加载 ====================

    async def _read_log_file(self, file_path: str, options: Dict[str, Any]) -> List[Dict[str, Any]]:
        """读取日志文件"""
        try:
            file_path = Path(file_path)
            if not file_path.exists():
                raise FileNotFoundError(f"日志文件不存在: {file_path}")

            # 异步读取文件
            content = await asyncio.to_thread(file_path.read_text, encoding="utf-8", errors="ignore")

            return await self._parse_log_text(content, options)

        except Exception as e:
            logger.error(f"读取日志文件失败: {e}")
            raise

    async def _parse_log_text(self, content: str, options: Dict[str, Any]) -> List[Dict[str, Any]]:
        """解析日志文本"""
        try:
            lines = content.splitlines()

            # 限制行数
            max_lines = options.get("max_lines", 0)
            if max_lines > 0:
                lines = lines[:max_lines]

            # 过滤空行
            lines = [line.strip() for line in lines if line.strip()]

            # 解析格式
            log_format = options.get("format", "generic")
            pattern = self.LOG_PATTERNS.get(log_format)

            log_entries = []
            for idx, line in enumerate(lines):
                entry = {
                    "line_number": idx + 1,
                    "raw": line
                }

                if pattern:
                    match = re.match(pattern, line)
                    if match:
                        entry.update(match.groupdict())

                log_entries.append(entry)

            return log_entries

        except Exception as e:
            logger.error(f"解析日志文本失败: {e}")
            raise

    # ==================== 解析日志 ====================

    async def _handle_parse(
        self,
        log_entries: List[Dict[str, Any]],
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """处理日志解析"""
        try:
            format_type = data.get("format", "generic")
            pattern = self.LOG_PATTERNS.get(format_type)

            if not pattern:
                return {
                    "success": False,
                    "message": f"不支持的日志格式: {format_type}"
                }

            parsed_entries = []
            success_count = 0

            for entry in log_entries:
                line = entry["raw"]
                match = re.match(pattern, line)

                parsed_entry = {
                    "line_number": entry["line_number"],
                    "raw": line,
                    "parsed": match is not None,
                    "fields": match.groupdict() if match else {}
                }

                if match:
                    success_count += 1

                parsed_entries.append(parsed_entry)

            return {
                "success": True,
                "message": f"解析完成: {success_count}/{len(log_entries)} 行成功",
                "format": format_type,
                "parsed_entries": parsed_entries[:100],  # 返回前100条
                "total_parsed": success_count,
                "total_lines": len(log_entries)
            }

        except Exception as e:
            logger.error(f"日志解析失败: {e}")
            return {
                "success": False,
                "message": f"日志解析失败: {str(e)}"
            }

    # ==================== 错误检测 ====================

    async def _handle_detect_errors(
        self,
        log_entries: List[Dict[str, Any]],
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """处理错误检测"""
        try:
            custom_patterns = data.get("patterns", [])
            error_levels = data.get("error_levels", ["ERROR", "FATAL", "CRITICAL"])

            # 合并错误模式
            patterns = self.ERROR_PATTERNS.copy()
            patterns.extend(custom_patterns)

            errors = []
            error_stats = defaultdict(int)

            for entry in log_entries:
                line = entry["raw"]

                # 检查错误级别
                if entry.get("level") in error_levels:
                    errors.append({
                        "line_number": entry["line_number"],
                        "type": "level",
                        "level": entry.get("level"),
                        "message": line[:200]  # 前200字符
                    })
                    error_stats[entry.get("level")] += 1
                    continue

                # 检查错误模式
                for pattern in patterns:
                    if re.search(pattern, line, re.IGNORECASE):
                        errors.append({
                            "line_number": entry["line_number"],
                            "type": "pattern",
                            "pattern": pattern,
                            "message": line[:200]
                        })
                        error_stats[pattern] += 1
                        break

            # 按类型分组
            errors_by_type = defaultdict(list)
            for error in errors:
                errors_by_type[error["type"]].append(error)

            return {
                "success": True,
                "message": f"检测到 {len(errors)} 个错误",
                "total_errors": len(errors),
                "errors": errors[:100],  # 返回前100个
                "errors_by_type": dict(errors_by_type),
                "error_stats": dict(error_stats)
            }

        except Exception as e:
            logger.error(f"错误检测失败: {e}")
            return {
                "success": False,
                "message": f"错误检测失败: {str(e)}"
            }

    # ==================== 统计分析 ====================

    async def _handle_analyze_statistics(
        self,
        log_entries: List[Dict[str, Any]],
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """处理统计分析"""
        try:
            # 级别统计
            level_counter = Counter()
            for entry in log_entries:
                level = entry.get("level", "UNKNOWN")
                level_counter[level] += 1

            # 时间统计（如果有timestamp字段）
            time_stats = {}
            entries_with_time = [e for e in log_entries if e.get("timestamp")]

            if entries_with_time:
                # 按小时统计
                hour_counter = Counter()
                for entry in entries_with_time:
                    try:
                        timestamp_str = entry["timestamp"]
                        # 尝试解析时间戳
                        # 这里简化处理，实际需要根据格式解析
                        hour_counter["all"] += 1
                    except:
                        pass

                time_stats["by_hour"] = dict(hour_counter)

            # 关键词统计
            keywords = data.get("keywords", [])
            keyword_stats = Counter()

            if keywords:
                for entry in log_entries:
                    line = entry["raw"].lower()
                    for keyword in keywords:
                        if keyword.lower() in line:
                            keyword_stats[keyword] += 1

            # 消息长度统计
            lengths = [len(entry["raw"]) for entry in log_entries]
            length_stats = {
                "min": min(lengths) if lengths else 0,
                "max": max(lengths) if lengths else 0,
                "avg": sum(lengths) / len(lengths) if lengths else 0
            }

            return {
                "success": True,
                "message": f"统计分析完成: {len(log_entries)} 行",
                "total_lines": len(log_entries),
                "level_distribution": dict(level_counter),
                "time_stats": time_stats,
                "keyword_stats": dict(keyword_stats),
                "length_stats": length_stats
            }

        except Exception as e:
            logger.error(f"统计分析失败: {e}")
            return {
                "success": False,
                "message": f"统计分析失败: {str(e)}"
            }

    # ==================== 搜索日志 ====================

    async def _handle_search(
        self,
        log_entries: List[Dict[str, Any]],
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """处理日志搜索"""
        try:
            keyword = data.get("keyword")
            pattern = data.get("pattern")
            case_sensitive = data.get("case_sensitive", False)
            max_results = data.get("max_results", 100)

            if not keyword and not pattern:
                return {
                    "success": False,
                    "message": "必须提供keyword或pattern参数"
                }

            results = []

            for entry in log_entries:
                line = entry["raw"]

                if keyword:
                    # 关键词搜索
                    if case_sensitive:
                        match = keyword in line
                    else:
                        match = keyword.lower() in line.lower()

                    if match:
                        results.append({
                            "line_number": entry["line_number"],
                            "content": line,
                            "match_type": "keyword"
                        })

                elif pattern:
                    # 正则表达式搜索
                    flags = 0 if case_sensitive else re.IGNORECASE
                    match = re.search(pattern, line, flags)

                    if match:
                        results.append({
                            "line_number": entry["line_number"],
                            "content": line,
                            "match_type": "pattern",
                            "match": match.group()
                        })

                if len(results) >= max_results:
                    break

            return {
                "success": True,
                "message": f"找到 {len(results)} 条匹配",
                "total_matches": len(results),
                "results": results
            }

        except Exception as e:
            logger.error(f"日志搜索失败: {e}")
            return {
                "success": False,
                "message": f"日志搜索失败: {str(e)}"
            }

    # ==================== 异常检测 ====================

    async def _handle_detect_anomalies(
        self,
        log_entries: List[Dict[str, Any]],
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """处理异常检测"""
        try:
            anomalies = []

            # 检测重复日志（可能是循环错误）
            if len(log_entries) > 10:
                recent_logs = [e["raw"] for e in log_entries[-10:]]
                if len(set(recent_logs)) <= 2:
                    anomalies.append({
                        "type": "repeated_logs",
                        "description": "检测到重复日志模式",
                        "severity": "warning",
                        "count": len([l for l in recent_logs if l == recent_logs[0]])
                    })

            # 检测日志级别突变
            if len(log_entries) > 50:
                recent_levels = [e.get("level", "INFO") for e in log_entries[-50:]]
                error_ratio = sum(1 for l in recent_levels if l in ["ERROR", "FATAL"]) / len(recent_levels)

                if error_ratio > 0.5:
                    anomalies.append({
                        "type": "level_spike",
                        "description": f"错误率异常升高: {error_ratio:.1%}",
                        "severity": "critical",
                        "ratio": error_ratio
                    })

            # 检测异常长的日志行
            avg_length = sum(len(e["raw"]) for e in log_entries) / len(log_entries)
            for entry in log_entries:
                if len(entry["raw"]) > avg_length * 5:
                    anomalies.append({
                        "type": "unusually_long_line",
                        "description": f"异常长的日志行: {len(entry['raw'])} 字符",
                        "severity": "info",
                        "line_number": entry["line_number"],
                        "length": len(entry["raw"])
                    })
                    break  # 只报告第一个

            # 检测日志中断（时间间隔异常）
            # 这里简化处理，实际需要解析时间戳

            return {
                "success": True,
                "message": f"检测到 {len(anomalies)} 个异常",
                "total_anomalies": len(anomalies),
                "anomalies": anomalies
            }

        except Exception as e:
            logger.error(f"异常检测失败: {e}")
            return {
                "success": False,
                "message": f"异常检测失败: {str(e)}"
            }

    # ==================== 生成报告 ====================

    async def _handle_generate_report(
        self,
        log_entries: List[Dict[str, Any]],
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """处理生成报告"""
        try:
            # 执行各种分析
            parse_result = await self._handle_parse(log_entries, data)
            error_result = await self._handle_detect_errors(log_entries, data)
            stats_result = await self._handle_analyze_statistics(log_entries, data)
            anomaly_result = await self._handle_detect_anomalies(log_entries, data)

            # 生成综合报告
            report = {
                "summary": {
                    "total_lines": len(log_entries),
                    "total_errors": error_result.get("total_errors", 0),
                    "total_anomalies": anomaly_result.get("total_anomalies", 0),
                    "generated_at": datetime.now().isoformat()
                },
                "parse_result": parse_result,
                "error_analysis": error_result,
                "statistics": stats_result,
                "anomalies": anomaly_result
            }

            return {
                "success": True,
                "message": "报告生成完成",
                "report": report
            }

        except Exception as e:
            logger.error(f"生成报告失败: {e}")
            return {
                "success": False,
                "message": f"生成报告失败: {str(e)}"
            }
