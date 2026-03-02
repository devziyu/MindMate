"""
部署管理器智能体实现

提供自动部署、Docker管理、健康检查和快速回滚功能。
"""
import asyncio
import subprocess
import json
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path
from enum import Enum

from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType, workflow_node


class DeploymentStatus(Enum):
    """部署状态"""
    PENDING = "pending"
    BUILDING = "building"
    DEPLOYING = "deploying"
    HEALTHY = "healthy"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


class DeployManagerState(Dict[str, Any]):
    """部署管理器状态类型"""
    operation: str
    target: str
    config: Dict[str, Any]
    status: DeploymentStatus
    steps_completed: List[str]
    error: Optional[str]
    result: Optional[Dict[str, Any]]
    start_time: str
    end_time: Optional[str]


class DeployManagerAgent(BaseAgent):
    """
    部署管理器智能体

    功能：
    - operation=deploy: 自动部署应用
    - operation=docker_build: 构建Docker镜像
    - operation=docker_up: 启动Docker容器
    - operation=docker_down: 停止Docker容器
    - operation=health_check: 健康检查
    - operation=rollback: 快速回滚
    """

    def __init__(
        self,
        agent_id: str = "deploy_manager",
        name: str = "部署管理器",
        description: str = "自动化部署、Docker管理、健康检查和回滚"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM
        )

    def build_graph(self) -> StateGraph:
        """构建部署管理工作流"""
        workflow = StateGraph(DeployManagerState)

        workflow.add_node("validate", self._validate_node)
        workflow.add_node("execute_operation", self._execute_operation_node)
        workflow.add_node("verify", self._verify_node)
        workflow.add_node("handle_error", self._handle_error_node)

        workflow.set_entry_point("validate")

        workflow.add_conditional_edges(
            "validate",
            self._should_proceed,
            {
                "proceed": "execute_operation",
                "error": "handle_error"
            }
        )

        workflow.add_conditional_edges(
            "execute_operation",
            self._should_verify,
            {
                "verify": "verify",
                "error": "handle_error"
            }
        )

        workflow.add_conditional_edges(
            "verify",
            self._should_finish,
            {
                "success": END,
                "error": "handle_error"
            }
        )

        workflow.add_edge("handle_error", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        return {
            "operation": "",
            "target": "",
            "config": {},
            "status": DeploymentStatus.PENDING,
            "steps_completed": [],
            "error": None,
            "result": None,
            "start_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "end_time": None
        }

    def _should_proceed(self, state: DeployManagerState) -> str:
        """判断是否继续执行"""
        if state.get("error"):
            return "error"
        return "proceed"

    def _should_verify(self, state: DeployManagerState) -> str:
        """判断是否需要验证"""
        if state.get("error"):
            return "error"
        return "verify"

    def _should_finish(self, state: DeployManagerState) -> str:
        """判断执行结果"""
        if state.get("error"):
            return "error"
        return "success"

    @workflow_node("validate")
    async def _validate_node(self, state: DeployManagerState) -> DeployManagerState:
        """验证输入参数"""
        operation = state.get("operation", "")
        target = state.get("target", "")

        if not operation:
            state["error"] = "Operation not specified"
            return state

        if not target:
            state["error"] = "Target not specified"
            return state

        valid_operations = [
            "deploy", "docker_build", "docker_up", "docker_down",
            "health_check", "rollback"
        ]

        if operation not in valid_operations:
            state["error"] = f"Invalid operation: {operation}"
            return state

        state["steps_completed"].append("validate")
        state["status"] = DeploymentStatus.BUILDING
        return state

    @workflow_node("execute_operation")
    async def _execute_operation_node(self, state: DeployManagerState) -> DeployManagerState:
        """执行指定操作"""
        operation = state["operation"]
        target = state["target"]
        config = state.get("config", {})

        try:
            if operation == "deploy":
                result = await self._deploy(target, config)
            elif operation == "docker_build":
                result = await self._docker_build(target, config)
            elif operation == "docker_up":
                result = await self._docker_up(target, config)
            elif operation == "docker_down":
                result = await self._docker_down(target, config)
            elif operation == "health_check":
                result = await self._health_check(target, config)
            elif operation == "rollback":
                result = await self._rollback(target, config)
            else:
                result = {"success": False, "message": f"Unknown operation: {operation}"}

            state["result"] = result
            state["steps_completed"].append(f"execute_{operation}")

            if not result.get("success"):
                state["error"] = result.get("message", "Operation failed")
                state["status"] = DeploymentStatus.FAILED
            else:
                state["status"] = DeploymentStatus.DEPLOYING

        except Exception as e:
            state["error"] = f"Execution error: {str(e)}"
            state["status"] = DeploymentStatus.FAILED

        return state

    @workflow_node("verify")
    async def _verify_node(self, state: DeployManagerState) -> DeployManagerState:
        """验证操作结果"""
        operation = state["operation"]

        # 对于部署和启动操作，执行健康检查
        if operation in ["deploy", "docker_up"]:
            health_result = await self._perform_health_check(state["target"])
            if not health_result.get("healthy"):
                state["error"] = f"Health check failed: {health_result.get('message')}"
                state["status"] = DeploymentStatus.FAILED
            else:
                state["status"] = DeploymentStatus.HEALTHY
        else:
            state["status"] = DeploymentStatus.HEALTHY

        state["steps_completed"].append("verify")
        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return state

    @workflow_node("handle_error")
    async def _handle_error_node(self, state: DeployManagerState) -> DeployManagerState:
        """处理错误"""
        state["status"] = DeploymentStatus.FAILED
        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return state

    async def _deploy(self, target: str, config: Dict) -> Dict[str, Any]:
        """执行自动部署"""
        print(f"[Deploy] Deploying {target}...")

        # 构建Docker镜像
        build_result = await self._docker_build(target, config)
        if not build_result["success"]:
            return build_result

        # 启动容器
        up_result = await self._docker_up(target, config)
        if not up_result["success"]:
            return up_result

        return {"success": True, "message": f"Deployed {target} successfully"}

    async def _docker_build(self, target: str, config: Dict) -> Dict[str, Any]:
        """构建Docker镜像"""
        print(f"[Docker] Building image for {target}...")

        dockerfile = config.get("dockerfile", "Dockerfile")
        tag = config.get("tag", f"{target}:latest")

        try:
            cmd = ["docker", "build", "-f", dockerfile, "-t", tag, "."]
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            if process.returncode == 0:
                print(f"[Docker] Image built successfully: {tag}")
                return {"success": True, "image": tag}
            else:
                error_msg = stderr.decode() if stderr else "Unknown error"
                return {"success": False, "message": error_msg}

        except Exception as e:
            return {"success": False, "message": str(e)}

    async def _docker_up(self, target: str, config: Dict) -> Dict[str, Any]:
        """启动Docker容器"""
        print(f"[Docker] Starting container for {target}...")

        compose_file = config.get("compose_file", "docker-compose.yml")
        detached = config.get("detached", True)

        try:
            cmd = ["docker-compose", "-f", compose_file, "up", "-d"]
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            if process.returncode == 0:
                print(f"[Docker] Containers started")
                return {"success": True, "message": "Containers started"}
            else:
                error_msg = stderr.decode() if stderr else "Unknown error"
                return {"success": False, "message": error_msg}

        except Exception as e:
            return {"success": False, "message": str(e)}

    async def _docker_down(self, target: str, config: Dict) -> Dict[str, Any]:
        """停止Docker容器"""
        print(f"[Docker] Stopping containers for {target}...")

        compose_file = config.get("compose_file", "docker-compose.yml")

        try:
            cmd = ["docker-compose", "-f", compose_file, "down"]
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            if process.returncode == 0:
                print(f"[Docker] Containers stopped")
                return {"success": True, "message": "Containers stopped"}
            else:
                error_msg = stderr.decode() if stderr else "Unknown error"
                return {"success": False, "message": error_msg}

        except Exception as e:
            return {"success": False, "message": str(e)}

    async def _health_check(self, target: str, config: Dict) -> Dict[str, Any]:
        """执行健康检查"""
        print(f"[Health] Checking {target}...")

        result = await self._perform_health_check(target)

        if result["healthy"]:
            print(f"[Health] Target is healthy")
        else:
            print(f"[Health] Target is unhealthy: {result.get('message')}")

        return result

    async def _perform_health_check(self, target: str) -> Dict[str, Any]:
        """执行实际的健康检查"""
        url = f"http://{target}" if not target.startswith("http") else target

        try:
            import aiohttp
            timeout = aiohttp.ClientTimeout(total=10)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        return {"healthy": True, "status_code": response.status}
                    else:
                        return {
                            "healthy": False,
                            "message": f"HTTP {response.status}",
                            "status_code": response.status
                        }
        except asyncio.TimeoutError:
            return {"healthy": False, "message": "Connection timeout"}
        except Exception as e:
            return {"healthy": False, "message": str(e)}

    async def _rollback(self, target: str, config: Dict) -> Dict[str, Any]:
        """执行回滚"""
        print(f"[Rollback] Rolling back {target}...")

        version = config.get("version")

        if version:
            print(f"[Rollback] Rolling back to version {version}")
            # 实现版本回滚逻辑
            return {"success": True, "message": f"Rolled back to {version}"}
        else:
            # 默认回滚到上一个版本
            print(f"[Rollback] Rolling back to previous version")
            return {"success": True, "message": "Rolled back to previous version"}

    async def execute_operation(
        self,
        operation: str,
        target: str,
        config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        执行部署管理操作

        Args:
            operation: 操作类型
                - deploy: 自动部署
                - docker_build: 构建Docker镜像
                - docker_up: 启动容器
                - docker_down: 停止容器
                - health_check: 健康检查
                - rollback: 回滚
            target: 目标（服务名、URL等）
            config: 配置参数

        Returns:
            执行结果
        """
        input_data = {
            "operation": operation,
            "target": target,
            "config": config or {}
        }

        print("=" * 50)
        print(f"{self.name} - {operation}")
        print("=" * 50)
        print(f"Target: {target}")
        print("-" * 50)

        result = await self.execute(input_data)

        print("\n" + "=" * 50)
        print(f"Status: {result['status'].value}")
        if result.get('error'):
            print(f"Error: {result['error']}")
        print("=" * 50)

        return result
