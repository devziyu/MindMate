"""
系统监控器智能体

统一的系统监控工具，支持进程监控、资源监控和性能分析。
"""
import asyncio
import platform
from typing import Dict, Any, Optional, List
from datetime import datetime
import logging
import psutil

from langgraph.graph import StateGraph, END

from agents.core.base import BaseAgent, AgentType, workflow_node

logger = logging.getLogger(__name__)


class SystemMonitorAgent(BaseAgent):
    """
    系统监控器智能体

    支持的操作：
    - processes: 进程监控
    - resources: 资源监控
    - performance: 性能分析
    """

    def __init__(
        self,
        agent_id: str = "system_monitor",
        name: str = "系统监控器",
        description: str = "统一的系统监控工具，支持多种监控操作"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM,
            version="2.0.0"
        )
        self.alert_history = []

    def build_graph(self) -> StateGraph:
        """构建系统监控工作流"""
        workflow = StateGraph(dict)

        workflow.add_node("validate_input", self._validate_input)
        workflow.add_node("execute_operation", self._execute_operation)
        workflow.add_node("analyze_results", self._analyze_results)
        workflow.add_node("generate_report", self._generate_report)

        workflow.set_entry_point("validate_input")
        workflow.add_edge("validate_input", "execute_operation")
        workflow.add_edge("execute_operation", "analyze_results")
        workflow.add_edge("analyze_results", "generate_report")
        workflow.add_edge("generate_report", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        return {
            "operation": "",
            "query_params": {},
            "options": {},
            "processes": [],
            "resources": {},
            "performance": {},
            "alerts": [],
            "errors": [],
            "timestamp": datetime.now().isoformat(),
            "status": "idle"
        }

    @workflow_node("validate_input")
    async def _validate_input(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """验证输入参数"""
        operation = state.get("operation", "")

        if not operation:
            state["errors"].append("No operation specified")
            state["status"] = "error"
            return state

        valid_operations = ["processes", "resources", "performance"]
        if operation not in valid_operations:
            state["errors"].append(f"Invalid operation: {operation}")
            state["status"] = "error"
            return state

        state["status"] = "validated"
        return state

    @workflow_node("execute_operation")
    async def _execute_operation(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """执行指定操作"""
        operation = state.get("operation", "")
        query_params = state.get("query_params", {})
        options = state.get("options", {})

        try:
            if operation == "processes":
                processes, alerts = await self._monitor_processes(query_params, options)
                state["processes"] = processes
                state["alerts"].extend(alerts)

            elif operation == "resources":
                resources = await self._monitor_resources(options)
                state["resources"] = resources

            elif operation == "performance":
                performance = await self._analyze_performance(options)
                state["performance"] = performance

            state["status"] = "success"

        except Exception as e:
            state["errors"].append(str(e))
            state["status"] = "error"
            logger.error(f"Error executing {operation}: {e}")

        return state

    async def _monitor_processes(
        self,
        query_params: Dict[str, Any],
        options: Dict[str, Any]
    ) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """监控进程"""
        query_type = query_params.get("type", "all")
        processes = []
        alerts = []

        try:
            if query_type == "all":
                # 获取所有进程
                for proc in psutil.process_iter(['pid', 'name', 'username', 'status']):
                    try:
                        pinfo = proc.as_dict(['pid', 'name', 'username', 'status'])
                        pinfo['cpu_percent'] = proc.cpu_percent(interval=0.1)
                        pinfo['memory_info'] = proc.memory_info()._asdict()
                        pinfo['create_time'] = datetime.fromtimestamp(proc.create_time()).isoformat()
                        processes.append(pinfo)
                    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                        pass

            elif query_type == "specific":
                # 查询特定进程
                if query_params.get("pid"):
                    try:
                        proc = psutil.Process(query_params["pid"])
                        processes.append(self._get_process_info(proc))
                    except psutil.NoSuchProcess:
                        pass

                if query_params.get("name"):
                    for proc in psutil.process_iter(['pid', 'name']):
                        try:
                            if proc.info['name'].lower() == query_params["name"].lower():
                                processes.append(self._get_process_info(proc))
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            pass

            elif query_type == "top":
                # 获取资源占用最高的进程
                limit = query_params.get("limit", 10)
                sort_by = query_params.get("sort_by", "cpu")

                all_processes = []
                for proc in psutil.process_iter(['pid', 'name']):
                    try:
                        info = self._get_process_info(proc)
                        if info:
                            all_processes.append(info)
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass

                # 排序
                if sort_by == "cpu":
                    all_processes.sort(key=lambda x: x.get("cpu_percent", 0), reverse=True)
                elif sort_by == "memory":
                    all_processes.sort(
                        key=lambda x: x.get("memory_info", {}).get("rss", 0),
                        reverse=True
                    )

                processes = all_processes[:limit]

            # 检查阈值
            cpu_threshold = options.get("cpu_threshold", 80.0)
            memory_threshold = options.get("memory_threshold", 80.0)

            total_mem = psutil.virtual_memory().total

            for proc in processes:
                # 检查CPU使用率
                cpu_percent = proc.get("cpu_percent", 0)
                if cpu_percent > cpu_threshold:
                    alerts.append({
                        "type": "high_cpu",
                        "pid": proc["pid"],
                        "name": proc.get("name", "unknown"),
                        "cpu_percent": cpu_percent,
                        "threshold": cpu_threshold,
                        "timestamp": datetime.now().isoformat()
                    })

                # 检查内存使用率
                memory = proc.get("memory_info", {}).get("rss", 0)
                memory_percent = (memory / total_mem) * 100
                if memory_percent > memory_threshold:
                    alerts.append({
                        "type": "high_memory",
                        "pid": proc["pid"],
                        "name": proc.get("name", "unknown"),
                        "memory_percent": round(memory_percent, 2),
                        "threshold": memory_threshold,
                        "timestamp": datetime.now().isoformat()
                    })

                # 检查僵尸进程
                if proc.get("status") == "zombie":
                    alerts.append({
                        "type": "zombie_process",
                        "pid": proc["pid"],
                        "name": proc.get("name", "unknown"),
                        "timestamp": datetime.now().isoformat()
                    })

        except Exception as e:
            logger.error(f"Process monitoring failed: {e}")

        return processes, alerts

    def _get_process_info(self, proc: psutil.Process) -> Dict[str, Any]:
        """获取进程详细信息"""
        try:
            info = {
                "pid": proc.pid,
                "name": proc.name(),
                "username": proc.username(),
                "status": proc.status(),
                "cpu_percent": proc.cpu_percent(interval=0.1),
                "memory_info": proc.memory_info()._asdict(),
                "create_time": datetime.fromtimestamp(proc.create_time()).isoformat(),
                "exe": proc.exe() if hasattr(proc, 'exe') else "",
                "cmdline": proc.cmdline() if hasattr(proc, 'cmdline') else [],
                "connections": len(proc.connections()) if hasattr(proc, 'connections') else 0,
                "num_threads": proc.num_threads() if hasattr(proc, 'num_threads') else 0
            }

            # 获取子进程
            if hasattr(proc, 'children'):
                info["children"] = [child.pid for child in proc.children()]

            return info

        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return {}

    async def _monitor_resources(self, options: Dict[str, Any]) -> Dict[str, Any]:
        """监控系统资源"""
        resources = {
            "cpu": {},
            "memory": {},
            "disk": {},
            "network": {}
        }

        try:
            # CPU信息
            resources["cpu"] = {
                "percent": psutil.cpu_percent(interval=1),
                "count_physical": psutil.cpu_count(logical=False),
                "count_logical": psutil.cpu_count(logical=True),
                "freq": psutil.cpu_freq()._asdict() if hasattr(psutil, 'cpu_freq') else {},
                "per_cpu": psutil.cpu_percent(interval=1, percpu=True)
            }

            # 内存信息
            mem = psutil.virtual_memory()
            resources["memory"] = {
                "total": mem.total,
                "available": mem.available,
                "used": mem.used,
                "free": mem.free,
                "percent": mem.percent,
                "swap": psutil.swap_memory()._asdict()
            }

            # 磁盘信息
            disk = psutil.disk_usage('/')
            resources["disk"] = {
                "total": disk.total,
                "used": disk.used,
                "free": disk.free,
                "percent": disk.percent,
                "partitions": [
                    {
                        "device": p.device,
                        "mountpoint": p.mountpoint,
                        "fstype": p.fstype
                    }
                    for p in psutil.disk_partitions()
                ],
                "io": psutil.disk_io_counters()._asdict() if hasattr(psutil, 'disk_io_counters') else {}
            }

            # 网络信息
            resources["network"] = {
                "io": psutil.net_io_counters()._asdict() if hasattr(psutil, 'net_io_counters') else {},
                "connections": len(psutil.net_connections()) if hasattr(psutil, 'net_connections') else 0,
                "interfaces": {
                    iface: [addr._asdict() for addr in addrs]
                    for iface, addrs in psutil.net_if_addrs().items()
                } if hasattr(psutil, 'net_if_addrs') else {}
            }

            # 系统信息
            resources["system"] = {
                "platform": platform.system(),
                "platform_release": platform.release(),
                "platform_version": platform.version(),
                "architecture": platform.machine(),
                "processor": platform.processor(),
                "boot_time": datetime.fromtimestamp(psutil.boot_time()).isoformat()
            }

        except Exception as e:
            logger.error(f"Resource monitoring failed: {e}")

        return resources

    async def _analyze_performance(self, options: Dict[str, Any]) -> Dict[str, Any]:
        """分析系统性能"""
        performance = {
            "summary": {},
            "bottlenecks": [],
            "recommendations": []
        }

        try:
            # CPU性能
            cpu_percent = psutil.cpu_percent(interval=1)
            performance["summary"]["cpu_status"] = "good" if cpu_percent < 70 else "warning" if cpu_percent < 90 else "critical"

            if cpu_percent > 90:
                performance["bottlenecks"].append({
                    "type": "cpu",
                    "severity": "high",
                    "message": f"CPU usage is very high: {cpu_percent}%"
                })
                performance["recommendations"].append("Consider killing unnecessary processes or upgrading CPU")

            # 内存性能
            mem = psutil.virtual_memory()
            performance["summary"]["memory_status"] = "good" if mem.percent < 70 else "warning" if mem.percent < 90 else "critical"

            if mem.percent > 90:
                performance["bottlenecks"].append({
                    "type": "memory",
                    "severity": "high",
                    "message": f"Memory usage is very high: {mem.percent}%"
                })
                performance["recommendations"].append("Consider closing memory-intensive applications or adding more RAM")

            # 磁盘性能
            disk = psutil.disk_usage('/')
            performance["summary"]["disk_status"] = "good" if disk.percent < 80 else "warning" if disk.percent < 90 else "critical"

            if disk.percent > 90:
                performance["bottlenecks"].append({
                    "type": "disk",
                    "severity": "high",
                    "message": f"Disk usage is very high: {disk.percent}%"
                })
                performance["recommendations"].append("Consider cleaning up disk space or adding more storage")

            # 进程数量
            process_count = len(list(psutil.process_iter()))
            performance["summary"]["process_count"] = process_count

            if process_count > 300:
                performance["bottlenecks"].append({
                    "type": "processes",
                    "severity": "medium",
                    "message": f"High number of processes: {process_count}"
                })
                performance["recommendations"].append("Consider terminating unnecessary processes")

            # 系统负载
            if hasattr(psutil, 'getloadavg'):
                load1, load5, load15 = psutil.getloadavg()
                cpu_count = psutil.cpu_count()
                performance["summary"]["load_average"] = {
                    "1min": load1,
                    "5min": load5,
                    "15min": load15
                }

                if load1 > cpu_count * 2:
                    performance["bottlenecks"].append({
                        "type": "load",
                        "severity": "high",
                        "message": f"System load is very high: {load1:.2f} (CPU count: {cpu_count})"
                    })

        except Exception as e:
            logger.error(f"Performance analysis failed: {e}")

        return performance

    @workflow_node("analyze_results")
    async def _analyze_results(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """分析监控结果"""
        operation = state.get("operation", "")

        if operation == "processes":
            processes = state.get("processes", [])
            state["statistics"] = self._analyze_processes_stats(processes)

        elif operation == "resources":
            resources = state.get("resources", {})
            state["resource_summary"] = self._summarize_resources(resources)

        elif operation == "performance":
            performance = state.get("performance", {})
            bottlenecks = performance.get("bottlenecks", [])
            if bottlenecks:
                self.alert_history.extend(bottlenecks)

        return state

    def _analyze_processes_stats(self, processes: List[Dict[str, Any]]) -> Dict[str, Any]:
        """分析进程统计信息"""
        stats = {
            "total": len(processes),
            "by_status": {},
            "total_cpu": 0,
            "total_memory": 0,
            "top_cpu": [],
            "top_memory": []
        }

        for proc in processes:
            # 统计状态
            status = proc.get("status", "unknown")
            stats["by_status"][status] = stats["by_status"].get(status, 0) + 1

            # 累计CPU和内存
            stats["total_cpu"] += proc.get("cpu_percent", 0)
            memory = proc.get("memory_info", {}).get("rss", 0)
            stats["total_memory"] += memory

        # 排序
        stats["top_cpu"] = sorted(processes, key=lambda x: x.get("cpu_percent", 0), reverse=True)[:5]
        stats["top_memory"] = sorted(
            processes,
            key=lambda x: x.get("memory_info", {}).get("rss", 0),
            reverse=True
        )[:5]

        return stats

    def _summarize_resources(self, resources: Dict[str, Any]) -> Dict[str, Any]:
        """总结资源使用情况"""
        summary = {
            "overall_status": "good",
            "issues": []
        }

        cpu = resources.get("cpu", {})
        if cpu.get("percent", 0) > 90:
            summary["overall_status"] = "critical"
            summary["issues"].append("CPU usage is critical")
        elif cpu.get("percent", 0) > 70:
            summary["overall_status"] = "warning"
            summary["issues"].append("CPU usage is high")

        memory = resources.get("memory", {})
        if memory.get("percent", 0) > 90:
            summary["overall_status"] = "critical"
            summary["issues"].append("Memory usage is critical")
        elif memory.get("percent", 0) > 70:
            if summary["overall_status"] != "critical":
                summary["overall_status"] = "warning"
            summary["issues"].append("Memory usage is high")

        disk = resources.get("disk", {})
        if disk.get("percent", 0) > 90:
            if summary["overall_status"] != "critical":
                summary["overall_status"] = "critical"
            summary["issues"].append("Disk usage is critical")
        elif disk.get("percent", 0) > 80:
            if summary["overall_status"] not in ["critical", "warning"]:
                summary["overall_status"] = "warning"
            summary["issues"].append("Disk usage is high")

        return summary

    @workflow_node("generate_report")
    async def _generate_report(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """生成监控报告"""
        operation = state.get("operation", "")

        # 设置状态
        state["status"] = "success" if len(state.get("errors", [])) == 0 else "error"

        # 创建报告结果
        state["report"] = {
            "success": len(state.get("errors", [])) == 0,
            "operation": operation,
            "timestamp": datetime.now().isoformat(),
            "metadata": {
                "agent_id": self.agent_id,
                "agent_version": self.version
            }
        }

        if operation == "processes":
            state["report"]["processes"] = state.get("processes", [])
            state["report"]["statistics"] = state.get("statistics", {})
            state["report"]["alerts"] = state.get("alerts", [])

        elif operation == "resources":
            state["report"]["resources"] = state.get("resources", {})
            state["report"]["summary"] = state.get("resource_summary", {})

        elif operation == "performance":
            state["report"]["performance"] = state.get("performance", {})

        state["report"]["errors"] = state.get("errors", [])

        return state

    async def execute_operation(
        self,
        operation: str,
        query_params: Dict = None,
        options: Dict = None
    ) -> Dict[str, Any]:
        """执行指定操作"""
        input_data = {
            "operation": operation,
            "query_params": query_params or {},
            "options": options or {}
        }

        print("=" * 50)
        print(f"{self.name} - {operation}")
        print("=" * 50)
        print("-" * 50)

        result = await self.execute(input_data)

        return result

    def kill_process(self, pid: int) -> bool:
        """终止进程"""
        try:
            proc = psutil.Process(pid)
            proc.terminate()
            return True
        except psutil.NoSuchProcess:
            return False
        except Exception as e:
            logger.error(f"Failed to kill process {pid}: {e}")
            return False
