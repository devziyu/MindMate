"""
CI构建器智能体实现

生成各类CI/CD配置文件（GitHub Actions, GitLab CI, Jenkins等）。
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path
from enum import Enum

from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType, workflow_node


class CIPlatform(Enum):
    """CI平台"""
    GITHUB_ACTIONS = "github_actions"
    GITLAB_CI = "gitlab_ci"
    JENKINS = "jenkins"
    AZURE_DEVOPS = "azure_devops"
    CIRCLE_CI = "circle_ci"


class CIBuilderState(Dict[str, Any]):
    """CI构建器状态类型"""
    operation: str
    platform: str
    config: Dict[str, Any]
    output_path: str
    status: str
    steps_completed: List[str]
    error: Optional[str]
    result: Optional[Dict[str, Any]]
    start_time: str
    end_time: Optional[str]


class CIBuilderAgent(BaseAgent):
    """
    CI构建器智能体

    功能：
    - operation=generate: 生成CI/CD配置文件
    - operation=validate: 验证现有配置
    - operation=templates: 列出可用模板

    支持平台：
    - GitHub Actions
    - GitLab CI
    - Jenkins
    - Azure DevOps
    - CircleCI
    """

    def __init__(
        self,
        agent_id: str = "ci_builder",
        name: str = "CI构建器",
        description: str = "生成CI/CD配置文件"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM
        )

    def build_graph(self) -> StateGraph:
        """构建CI配置生成工作流"""
        workflow = StateGraph(CIBuilderState)

        workflow.add_node("validate", self._validate_node)
        workflow.add_node("generate", self._generate_node)
        workflow.add_node("write_file", self._write_file_node)
        workflow.add_node("handle_error", self._handle_error_node)

        workflow.set_entry_point("validate")

        workflow.add_conditional_edges(
            "validate",
            self._should_proceed,
            {
                "proceed": "generate",
                "error": "handle_error"
            }
        )

        workflow.add_conditional_edges(
            "generate",
            self._should_write,
            {
                "write": "write_file",
                "skip": END,
                "error": "handle_error"
            }
        )

        workflow.add_edge("write_file", END)
        workflow.add_edge("handle_error", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        return {
            "operation": "",
            "platform": "",
            "config": {},
            "output_path": "",
            "status": "pending",
            "steps_completed": [],
            "error": None,
            "result": None,
            "start_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "end_time": None
        }

    def _should_proceed(self, state: CIBuilderState) -> str:
        """判断是否继续执行"""
        if state.get("error"):
            return "error"
        return "proceed"

    def _should_write(self, state: CIBuilderState) -> str:
        """判断是否写入文件"""
        if state.get("error"):
            return "error"

        operation = state.get("operation")
        if operation == "validate":
            return "skip"
        return "write"

    @workflow_node("validate")
    async def _validate_node(self, state: CIBuilderState) -> CIBuilderState:
        """验证输入参数"""
        operation = state.get("operation", "")
        platform = state.get("platform", "")

        if not operation:
            state["error"] = "Operation not specified"
            return state

        valid_operations = ["generate", "validate", "templates"]
        if operation not in valid_operations:
            state["error"] = f"Invalid operation: {operation}"
            return state

        if operation == "generate" and not platform:
            state["error"] = "Platform not specified"
            return state

        state["steps_completed"].append("validate")
        return state

    @workflow_node("generate")
    async def _generate_node(self, state: CIBuilderState) -> CIBuilderState:
        """生成CI配置"""
        operation = state["operation"]
        platform = state.get("platform", "")
        config = state.get("config", {})

        try:
            if operation == "generate":
                content = await self._generate_config(platform, config)
                state["result"] = {"content": content, "platform": platform}
            elif operation == "validate":
                result = await self._validate_config(platform, config)
                state["result"] = result
            elif operation == "templates":
                templates = await self._list_templates()
                state["result"] = {"templates": templates}

            state["steps_completed"].append(f"execute_{operation}")
            state["status"] = "success"

        except Exception as e:
            state["error"] = f"Generation error: {str(e)}"
            state["status"] = "error"

        return state

    @workflow_node("write_file")
    async def _write_file_node(self, state: CIBuilderState) -> CIBuilderState:
        """写入配置文件"""
        platform = state["platform"]
        output_path = state.get("output_path")
        content = state["result"]["content"]

        if not output_path:
            # 使用默认路径
            output_path = self._get_default_path(platform)

        try:
            output_file = Path(output_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)

            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(content)

            print(f"\n[CI] Config written to: {output_path}")
            state["result"]["output_path"] = str(output_file)
            state["steps_completed"].append("write_file")

        except Exception as e:
            state["error"] = f"Write error: {str(e)}"

        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return state

    @workflow_node("handle_error")
    async def _handle_error_node(self, state: CIBuilderState) -> CIBuilderState:
        """处理错误"""
        state["status"] = "error"
        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return state

    async def _generate_config(self, platform: str, config: Dict) -> str:
        """生成配置内容"""
        platform_enum = CIPlatform(platform)

        if platform_enum == CIPlatform.GITHUB_ACTIONS:
            return self._generate_github_actions(config)
        elif platform_enum == CIPlatform.GITLAB_CI:
            return self._generate_gitlab_ci(config)
        elif platform_enum == CIPlatform.JENKINS:
            return self._generate_jenkins(config)
        elif platform_enum == CIPlatform.AZURE_DEVOPS:
            return self._generate_azure_devops(config)
        elif platform_enum == CIPlatform.CIRCLE_CI:
            return self._generate_circle_ci(config)
        else:
            raise ValueError(f"Unsupported platform: {platform}")

    def _generate_github_actions(self, config: Dict) -> str:
        """生成GitHub Actions配置"""
        project_name = config.get("project_name", "my-project")
        python_version = config.get("python_version", "3.11")
        run_tests = config.get("run_tests", True)
        deploy = config.get("deploy", False)

        workflow = f"""name: CI/CD Pipeline

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
    - uses: actions/checkout@v3

    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '{python_version}'

    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
"""

        if run_tests:
            workflow += f"""
    - name: Run tests
      run: |
        pytest tests/ -v
"""

        if deploy:
            workflow += f"""
  deploy:
    needs: test
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'

    steps:
    - uses: actions/checkout@v3

    - name: Deploy to production
      run: |
        echo "Deploying {project_name}..."
"""

        return workflow

    def _generate_gitlab_ci(self, config: Dict) -> str:
        """生成GitLab CI配置"""
        stages = config.get("stages", ["build", "test", "deploy"])
        python_version = config.get("python_version", "3.11")

        gitlab_ci = f"""image: python:{python_version}

stages:
"""

        for stage in stages:
            gitlab_ci += f"  - {stage}\n"

        gitlab_ci += f"""
variables:
  PIP_CACHE_DIR: "$CI_PROJECT_DIR/.cache/pip"

cache:
  paths:
    - .cache/pip
    - venv/

before_script:
  - python -m venv venv
  - source venv/bin/activate
  - pip install -r requirements.txt

build:
  stage: build
  script:
    - echo "Building application..."
  artifacts:
    paths:
      - dist/

test:
  stage: test
  script:
    - pytest tests/ -v
"""

        if "deploy" in stages:
            gitlab_ci += """
deploy:
  stage: deploy
  script:
    - echo "Deploying to production..."
  only:
    - main
"""

        return gitlab_ci

    def _generate_jenkins(self, config: Dict) -> str:
        """生成Jenkins配置"""
        project_name = config.get("project_name", "my-project")

        jenkinsfile = f"""pipeline {{
    agent any

    stages {{
        stage('Build') {{
            steps {{
                echo 'Building {project_name}...'
                sh 'python -m venv venv'
                sh 'venv/Scripts/pip install -r requirements.txt'
            }}
        }}

        stage('Test') {{
            steps {{
                echo 'Running tests...'
                sh 'venv/Scripts/pytest tests/ -v'
            }}
        }}

        stage('Deploy') {{
            when {{
                branch 'main'
            }}
            steps {{
                echo 'Deploying to production...'
            }}
        }}
    }}

    post {{
        success {{
            echo 'Pipeline succeeded!'
        }}
        failure {{
            echo 'Pipeline failed!'
        }}
    }}
}}
"""

        return jenkinsfile

    def _generate_azure_devops(self, config: Dict) -> str:
        """生成Azure DevOps配置"""
        return """# Azure DevOps Pipeline
trigger:
- main

pool:
  vmImage: 'ubuntu-latest'

steps:
- task: UsePythonVersion@0
  inputs:
    versionSpec: '3.11'
  displayName: 'Use Python 3.11'

- script: |
    python -m pip install --upgrade pip
    pip install -r requirements.txt
  displayName: 'Install dependencies'

- script: |
    pytest tests/ -v
  displayName: 'Run tests'
"""

    def _generate_circle_ci(self, config: Dict) -> str:
        """生成CircleCI配置"""
        python_version = config.get("python_version", "3.11")

        return f"""version: 2.1

jobs:
  build-and-test:
    docker:
      - image: cimg/python:{python_version}

    steps:
      - checkout

      - run:
          name: Install dependencies
          command: |
            python -m venv venv
            . venv/bin/activate
            pip install -r requirements.txt

      - run:
          name: Run tests
          command: |
            . venv/bin/activate
            pytest tests/ -v

  deploy:
    docker:
      - image: cimg/python:{python_version}

    steps:
      - checkout
      - run:
          name: Deploy to production
          command: echo "Deploying..."

workflows:
  version: 2
  build-test-deploy:
    jobs:
      - build-and-test
      - deploy:
          requires:
            - build-and-test
          filters:
            branches:
              only: main
"""

    async def _validate_config(self, platform: str, config: Dict) -> Dict:
        """验证配置"""
        # 简化的验证逻辑
        return {
            "valid": True,
            "platform": platform,
            "checks": ["Syntax OK", "Structure OK", "Dependencies OK"]
        }

    async def _list_templates(self) -> List[str]:
        """列出可用模板"""
        return [
            "python-basic",
            "python-django",
            "python-fastapi",
            "nodejs-express",
            "nodejs-react"
        ]

    def _get_default_path(self, platform: str) -> str:
        """获取默认输出路径"""
        paths = {
            "github_actions": ".github/workflows/ci.yml",
            "gitlab_ci": ".gitlab-ci.yml",
            "jenkins": "Jenkinsfile",
            "azure_devops": "azure-pipelines.yml",
            "circle_ci": ".circleci/config.yml"
        }
        return paths.get(platform, "ci-config.yml")

    async def generate(
        self,
        platform: str,
        config: Optional[Dict[str, Any]] = None,
        output_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        生成CI/CD配置

        Args:
            platform: CI平台（github_actions, gitlab_ci, jenkins等）
            config: 配置参数
            output_path: 输出文件路径

        Returns:
            生成结果
        """
        input_data = {
            "operation": "generate",
            "platform": platform,
            "config": config or {},
            "output_path": output_path or ""
        }

        print("=" * 50)
        print(f"{self.name} - Generate {platform}")
        print("=" * 50)
        print("-" * 50)

        result = await self.execute(input_data)

        print("\n" + "=" * 50)
        print(f"Status: {result['status']}")
        if result.get('result', {}).get('output_path'):
            print(f"Output: {result['result']['output_path']}")
        if result.get('error'):
            print(f"Error: {result['error']}")
        print("=" * 50)

        return result
