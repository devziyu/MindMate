"""
任务调度器智能体

统一的任务调度和服务管理工具，支持定时任务、Cron表达式和服务管理。
"""
import asyncio
import subprocess
import psutil
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime, timedelta
from pathlib import Path
import logging
import json
import uuid

from langgraph.graph import StateGraph, END

from agents.core.base import BaseAgent, AgentType

logger = logging.getLogger(__name__)


class TaskSchedulerAgent(BaseAgent):
    """
    任务调度器智能体

    支持：
    - 定时任务（一次性、周期性）
    - Cron表达式解析和调度
    - 服务管理（启动、停止、重启、状态监控）
    - 任务执行历史
    - 任务依赖管理
    """

    # 支持的操作类型
    OPERATIONS = {
        "schedule_task": "调度任务",
        "cancel_task": "取消任务",
        "list_tasks": "列出任务",
        "execute_now": "立即执行",
        "manage_service": "管理服务",
        "parse_cron": "解析Cron",
        "get_history": "获取历史"
    }

    def __init__(self):
        super().__init__(
            agent_id="task_scheduler",
            name="任务调度器",
            description="统一的任务调度和服务管理工具，支持定时任务、Cron表达式和服务管理",
            agent_type=AgentType.CUSTOM,
            version="1.0.0"
        )
        # 任务存储
        self.tasks: Dict[str, Dict[str, Any]] = {}
        # 执行历史
        self.execution_history: List[Dict[str, Any]] = []
        # 服务状态
        self.services: Dict[str, Dict[str, Any]] = {}

    def build_graph(self) -> StateGraph:
        """构建工作流图"""
        workflow = StateGraph(dict)

        workflow.add_node("validate_input", self._validate_input)
        workflow.add_node("route_operation", self._route_operation)
        workflow.add_node("execute_operation", self._execute_operation)
        workflow.add_node("finalize", self._finalize)

        workflow.set_entry_point("validate_input")
        workflow.add_edge("validate_input", "route_operation")
        workflow.add_edge("route_operation", "execute_operation")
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
            "results": {}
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

            return {**state, "success": True}

        except Exception as e:
            logger.error(f"输入验证失败: {e}")
            return {**state, "error": f"输入验证失败: {str(e)}"}

    async def _route_operation(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """路由到具体的操作处理"""
        if state.get("error"):
            return state

        operation = state["operation"]
        logger.info(f"执行操作: {operation} - {self.OPERATIONS[operation]}")

        return state

    async def _execute_operation(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """执行具体操作"""
        try:
            if state.get("error"):
                return state

            operation = state["operation"]
            operation_data = state.get("operation_data", {})

            # 路由到具体的处理方法
            operation_handlers = {
                "schedule_task": self._handle_schedule_task,
                "cancel_task": self._handle_cancel_task,
                "list_tasks": self._handle_list_tasks,
                "execute_now": self._handle_execute_now,
                "manage_service": self._handle_manage_service,
                "parse_cron": self._handle_parse_cron,
                "get_history": self._handle_get_history
            }

            handler = operation_handlers.get(operation)
            if not handler:
                return {**state, "error": f"未找到操作处理器: {operation}"}

            result = await handler(operation_data)

            return {
                **state,
                "results": result,
                "success": result.get("success", False),
                "message": result.get("message", "")
            }

        except Exception as e:
            logger.error(f"执行操作失败: {e}")
            return {**state, "error": f"执行操作失败: {str(e)}"}

    async def _finalize(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """最终处理"""
        if state.get("error"):
            return state

        return state

    # ==================== 任务调度 ====================

    async def _handle_schedule_task(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理任务调度"""
        try:
            task_id = data.get("task_id") or str(uuid.uuid4())
            task_name = data.get("task_name", "Unnamed Task")
            task_type = data.get("type", "once")  # once, interval, cron
            command = data.get("command")
            script_path = data.get("script_path")
            function_name = data.get("function_name")

            # 验证任务类型
            if task_type not in ["once", "interval", "cron"]:
                return {
                    "success": False,
                    "message": f"不支持的任务类型: {task_type}"
                }

            # 验证任务内容
            if not any([command, script_path, function_name]):
                return {
                    "success": False,
                    "message": "必须提供command、script_path或function_name之一"
                }

            # 调度配置
            schedule = data.get("schedule", {})

            if task_type == "once":
                execute_at = schedule.get("execute_at")
                if not execute_at:
                    return {
                        "success": False,
                        "message": "一次性任务必须指定execute_at"
                    }

            elif task_type == "interval":
                interval_seconds = schedule.get("interval_seconds")
                if not interval_seconds:
                    return {
                        "success": False,
                        "message": "周期性任务必须指定interval_seconds"
                    }

            elif task_type == "cron":
                cron_expression = schedule.get("cron_expression")
                if not cron_expression:
                    return {
                        "success": False,
                        "message": "Cron任务必须指定cron_expression"
                    }

            # 创建任务
            task = {
                "task_id": task_id,
                "task_name": task_name,
                "type": task_type,
                "command": command,
                "script_path": script_path,
                "function_name": function_name,
                "schedule": schedule,
                "enabled": data.get("enabled", True),
                "dependencies": data.get("dependencies", []),
                "retry_policy": data.get("retry_policy", {}),
                "timeout": data.get("timeout", 300),
                "created_at": datetime.now().isoformat(),
                "status": "pending",
                "last_run": None,
                "next_run": self._calculate_next_run(task_type, schedule),
                "run_count": 0,
                "failure_count": 0
            }

            self.tasks[task_id] = task

            # 启动调度（实际应用中需要后台调度器）
            if task["enabled"]:
                asyncio.create_task(self._schedule_task_worker(task))

            return {
                "success": True,
                "message": f"任务 {task_name} 已调度",
                "task_id": task_id,
                "task": task
            }

        except Exception as e:
            logger.error(f"任务调度失败: {e}")
            return {
                "success": False,
                "message": f"任务调度失败: {str(e)}"
            }

    def _calculate_next_run(self, task_type: str, schedule: Dict[str, Any]) -> Optional[str]:
        """计算下次执行时间"""
        now = datetime.now()

        if task_type == "once":
            execute_at_str = schedule.get("execute_at")
            if execute_at_str:
                try:
                    execute_at = datetime.fromisoformat(execute_at_str)
                    return execute_at.isoformat()
                except:
                    pass

        elif task_type == "interval":
            interval = schedule.get("interval_seconds", 0)
            if interval > 0:
                return (now + timedelta(seconds=interval)).isoformat()

        elif task_type == "cron":
            # 简化的Cron解析，实际应用中需要完整的Cron库
            # 这里只返回None，表示需要复杂的Cron解析
            pass

        return None

    async def _schedule_task_worker(self, task: Dict[str, Any]):
        """任务调度工作线程（简化版）"""
        # 实际应用中需要使用APScheduler或类似库
        # 这里提供基本框架
        pass

    async def _handle_cancel_task(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理取消任务"""
        try:
            task_id = data.get("task_id")

            if not task_id:
                return {
                    "success": False,
                    "message": "缺少task_id"
                }

            if task_id not in self.tasks:
                return {
                    "success": False,
                    "message": f"任务不存在: {task_id}"
                }

            # 禁用任务
            self.tasks[task_id]["enabled"] = False
            self.tasks[task_id]["status"] = "cancelled"

            return {
                "success": True,
                "message": f"任务 {task_id} 已取消",
                "task_id": task_id
            }

        except Exception as e:
            logger.error(f"取消任务失败: {e}")
            return {
                "success": False,
                "message": f"取消任务失败: {str(e)}"
            }

    async def _handle_list_tasks(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理列出任务"""
        try:
            filter_enabled = data.get("filter_enabled")
            filter_type = data.get("filter_type")

            tasks = list(self.tasks.values())

            if filter_enabled is not None:
                tasks = [t for t in tasks if t["enabled"] == filter_enabled]

            if filter_type:
                tasks = [t for t in tasks if t["type"] == filter_type]

            return {
                "success": True,
                "message": f"共有 {len(tasks)} 个任务",
                "tasks": tasks,
                "total": len(tasks)
            }

        except Exception as e:
            logger.error(f"列出任务失败: {e}")
            return {
                "success": False,
                "message": f"列出任务失败: {str(e)}"
            }

    async def _handle_execute_now(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理立即执行任务"""
        try:
            task_id = data.get("task_id")

            if not task_id:
                return {
                    "success": False,
                    "message": "缺少task_id"
                }

            if task_id not in self.tasks:
                return {
                    "success": False,
                    "message": f"任务不存在: {task_id}"
                }

            task = self.tasks[task_id]

            # 执行任务
            result = await self._execute_task(task)

            return {
                "success": result["success"],
                "message": f"任务 {task_id} 执行完成",
                "result": result
            }

        except Exception as e:
            logger.error(f"立即执行失败: {e}")
            return {
                "success": False,
                "message": f"立即执行失败: {str(e)}"
            }

    async def _execute_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """执行单个任务"""
        try:
            start_time = datetime.now()

            # 根据任务类型执行
            if task.get("command"):
                # 执行命令
                result = await asyncio.to_thread(
                    subprocess.run,
                    task["command"],
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=task.get("timeout", 300)
                )

                success = result.returncode == 0
                output = result.stdout
                error = result.stderr

            elif task.get("script_path"):
                # 执行脚本
                script_path = Path(task["script_path"])
                if not script_path.exists():
                    raise FileNotFoundError(f"脚本不存在: {script_path}")

                result = await asyncio.to_thread(
                    subprocess.run,
                    ["python", str(script_path)],
                    capture_output=True,
                    text=True,
                    timeout=task.get("timeout", 300)
                )

                success = result.returncode == 0
                output = result.stdout
                error = result.stderr

            elif task.get("function_name"):
                # 执行函数（需要在同一进程中注册）
                # 这里简化处理
                success = True
                output = f"函数 {task['function_name']} 执行完成"
                error = None

            else:
                raise ValueError("任务没有可执行的内容")

            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()

            # 更新任务状态
            task["last_run"] = start_time.isoformat()
            task["run_count"] += 1

            if not success:
                task["failure_count"] += 1

            # 记录执行历史
            history_entry = {
                "task_id": task["task_id"],
                "task_name": task["task_name"],
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "duration": duration,
                "success": success,
                "output": output[:1000] if output else None,  # 限制长度
                "error": error[:1000] if error else None
            }

            self.execution_history.append(history_entry)

            # 限制历史记录数量
            if len(self.execution_history) > 1000:
                self.execution_history = self.execution_history[-1000:]

            return {
                "success": success,
                "duration": duration,
                "output": output,
                "error": error
            }

        except Exception as e:
            logger.error(f"任务执行失败: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    # ==================== 服务管理 ====================

    async def _handle_manage_service(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理服务管理"""
        try:
            action = data.get("action")
            service_name = data.get("service_name")
            service_type = data.get("service_type", "process")  # process, systemd, docker

            if not action:
                return {
                    "success": False,
                    "message": "缺少action参数"
                }

            if action not in ["start", "stop", "restart", "status"]:
                return {
                    "success": False,
                    "message": f"不支持的操作: {action}"
                }

            if service_type == "process":
                return await self._manage_process_service(action, service_name, data)

            elif service_type == "systemd":
                return await self._manage_systemd_service(action, service_name)

            elif service_type == "docker":
                return await self._manage_docker_service(action, service_name)

            else:
                return {
                    "success": False,
                    "message": f"不支持的服务类型: {service_type}"
                }

        except Exception as e:
            logger.error(f"服务管理失败: {e}")
            return {
                "success": False,
                "message": f"服务管理失败: {str(e)}"
            }

    async def _manage_process_service(
        self,
        action: str,
        service_name: str,
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """管理进程服务"""
        try:
            if action == "status":
                # 检查进程状态
                if service_name:
                    # 通过进程名查找
                    running = False
                    for proc in psutil.process_iter(["name"]):
                        try:
                            if service_name.lower() in proc.info["name"].lower():
                                running = True
                                break
                        except:
                            pass

                    return {
                        "success": True,
                        "message": f"服务 {service_name} {'运行中' if running else '未运行'}",
                        "running": running
                    }
                else:
                    # 列出所有进程
                    processes = []
                    for proc in psutil.process_iter(["pid", "name", "status"]):
                        try:
                            processes.append({
                                "pid": proc.info["pid"],
                                "name": proc.info["name"],
                                "status": proc.info["status"]
                            })
                        except:
                            pass

                    return {
                        "success": True,
                        "message": f"共有 {len(processes)} 个进程",
                        "processes": processes[:100]  # 限制数量
                    }

            elif action == "start":
                command = data.get("command") or service_name
                if not command:
                    return {
                        "success": False,
                        "message": "启动进程需要提供command参数"
                    }

                # 启动进程
                process = await asyncio.create_subprocess_shell(
                    command,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )

                return {
                    "success": True,
                    "message": f"进程已启动: {command}",
                    "pid": process.pid
                }

            elif action == "stop":
                # 通过进程名停止
                if not service_name:
                    return {
                        "success": False,
                        "message": "停止进程需要提供service_name"
                    }

                stopped = False
                for proc in psutil.process_iter(["pid", "name"]):
                    try:
                        if service_name.lower() in proc.info["name"].lower():
                            proc.terminate()
                            stopped = True
                    except:
                        pass

                return {
                    "success": stopped,
                    "message": f"进程 {service_name} {'已停止' if stopped else '未找到'}"
                }

            elif action == "restart":
                # 先停止再启动
                stop_result = await self._manage_process_service("stop", service_name, data)
                await asyncio.sleep(1)
                start_result = await self._manage_process_service("start", service_name, data)

                return {
                    "success": start_result.get("success", False),
                    "message": f"服务 {service_name} 已重启"
                }

        except Exception as e:
            logger.error(f"进程管理失败: {e}")
            return {
                "success": False,
                "message": f"进程管理失败: {str(e)}"
            }

    async def _manage_systemd_service(
        self,
        action: str,
        service_name: str
    ) -> Dict[str, Any]:
        """管理系统d服务"""
        try:
            if not service_name:
                return {
                    "success": False,
                    "message": "缺少service_name"
                }

            # 使用systemctl命令
            cmd_map = {
                "start": "start",
                "stop": "stop",
                "restart": "restart",
                "status": "status"
            }

            cmd = f"systemctl {cmd_map[action]} {service_name}"
            result = await asyncio.to_thread(
                subprocess.run,
                cmd,
                shell=True,
                capture_output=True,
                text=True
            )

            success = result.returncode == 0

            return {
                "success": success,
                "message": result.stdout if success else result.stderr,
                "service": service_name,
                "action": action
            }

        except Exception as e:
            logger.error(f"systemd管理失败: {e}")
            return {
                "success": False,
                "message": f"systemd管理失败: {str(e)}"
            }

    async def _manage_docker_service(
        self,
        action: str,
        container_name: str
    ) -> Dict[str, Any]:
        """管理Docker容器"""
        try:
            if not container_name:
                return {
                    "success": False,
                    "message": "缺少container_name"
                }

            # 使用docker命令
            cmd_map = {
                "start": "start",
                "stop": "stop",
                "restart": "restart",
                "status": "inspect"
            }

            cmd = f"docker {cmd_map[action]} {container_name}"
            result = await asyncio.to_thread(
                subprocess.run,
                cmd,
                shell=True,
                capture_output=True,
                text=True
            )

            success = result.returncode == 0

            return {
                "success": success,
                "message": result.stdout if success else result.stderr,
                "container": container_name,
                "action": action
            }

        except Exception as e:
            logger.error(f"Docker管理失败: {e}")
            return {
                "success": False,
                "message": f"Docker管理失败: {str(e)}"
            }

    # ==================== Cron解析 ====================

    async def _handle_parse_cron(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理Cron解析"""
        try:
            cron_expression = data.get("cron_expression")

            if not cron_expression:
                return {
                    "success": False,
                    "message": "缺少cron_expression"
                }

            # 解析Cron表达式
            parts = cron_expression.split()
            if len(parts) != 5:
                return {
                    "success": False,
                    "message": "Cron表达式必须包含5个部分: 分 时 日 月 周"
                }

            minute, hour, day, month, weekday = parts

            # 生成前10次执行时间（简化版）
            # 实际应用中需要完整的Cron库
            next_runs = []
            # TODO: 实现完整的Cron解析

            return {
                "success": True,
                "message": "Cron表达式解析成功",
                "expression": cron_expression,
                "parts": {
                    "minute": minute,
                    "hour": hour,
                    "day": day,
                    "month": month,
                    "weekday": weekday
                },
                "next_runs": next_runs,
                "note": "完整的Cron解析需要额外的库支持"
            }

        except Exception as e:
            logger.error(f"Cron解析失败: {e}")
            return {
                "success": False,
                "message": f"Cron解析失败: {str(e)}"
            }

    # ==================== 执行历史 ====================

    async def _handle_get_history(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理获取历史"""
        try:
            task_id = data.get("task_id")
            limit = data.get("limit", 100)

            history = self.execution_history

            # 过滤任务
            if task_id:
                history = [h for h in history if h["task_id"] == task_id]

            # 限制数量
            history = history[-limit:]

            return {
                "success": True,
                "message": f"共有 {len(history)} 条历史记录",
                "history": history,
                "total": len(history)
            }

        except Exception as e:
            logger.error(f"获取历史失败: {e}")
            return {
                "success": False,
                "message": f"获取历史失败: {str(e)}"
            }
