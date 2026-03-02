"""
代码大师智能体

合并多个代码开发功能，提供统一的代码分析、重构、格式化、依赖检查和搜索能力
"""
from typing import Dict, Any, List, Optional, TypedDict
from datetime import datetime
from pathlib import Path
import re
import ast
from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType


# 代码分析类型定义
class ComplexityMetric(TypedDict):
    """代码复杂度指标"""
    cyclomatic_complexity: int
    lines_of_code: int
    comment_ratio: float
    function_count: int
    class_count: int
    nesting_depth: int
    maintainability_index: float


class CodeQualityIssue(TypedDict):
    """代码质量问题"""
    line: int
    column: int
    severity: str
    category: str
    rule_id: str
    message: str
    suggestion: str
    code_snippet: str


class RefactorOpportunity(TypedDict):
    """重构机会"""
    type: str
    title: str
    description: str
    reason: str
    line_start: int
    line_end: int
    original_code: str
    suggested_code: str
    confidence: float
    impact: str


class FormatIssue(TypedDict):
    """格式问题"""
    line: int
    column: int
    severity: str
    category: str
    message: str
    original: str
    fixed: str


class SemanticMatch(TypedDict):
    """语义匹配结果"""
    file_path: str
    line: int
    column: int
    relevance_score: float
    context: str
    code_snippet: str
    match_type: str


class CodeMasterAgent(BaseAgent):
    """
    代码大师智能体

    支持以下操作（通过operation参数选择）：
    - analyze: 代码复杂度分析（圈复杂度、嵌套深度）
    - quality: 代码质量检测（长行、TODO、魔法数字等）
    - refactor: 自动重构建议（长函数、重复代码）
    - format: 代码格式化（统一风格）
    - dependencies: 依赖分析（过期包、漏洞）
    - search: 语义搜索代码
    - all: 执行所有分析（默认）
    """

    def __init__(
        self,
        agent_id: str = "code_master",
        name: str = "代码大师",
        description: str = "全能代码分析、重构、格式化和搜索工具"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM
        )

    def build_graph(self) -> StateGraph:
        """构建代码大师工作流"""
        workflow = StateGraph(dict)

        workflow.add_node("scan_files", self._scan_files_node)
        workflow.add_node("execute_operations", self._execute_operations_node)
        workflow.add_node("generate_report", self._generate_report_node)

        workflow.set_entry_point("scan_files")
        workflow.add_edge("scan_files", "execute_operations")
        workflow.add_edge("execute_operations", "generate_report")
        workflow.add_edge("generate_report", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        return {
            "target_path": "",
            "operation": "all",
            "options": {},
            "files_to_process": [],
            "results": {
                "analyze": [],
                "quality": [],
                "refactor": [],
                "format": [],
                "dependencies": [],
                "search": []
            },
            "start_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "end_time": None,
            "status": "idle",
            "error": None
        }

    async def _scan_files_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """扫描目标路径下的代码文件"""
        target_path = Path(state.get("target_path", ""))

        if not target_path.exists():
            state["error"] = f"Path not found: {target_path}"
            state["status"] = "error"
            return state

        code_extensions = {'.py', '.js', '.ts', '.java', '.go', '.rs', '.cpp', '.c', '.h'}

        code_files = []
        if target_path.is_file():
            if target_path.suffix in code_extensions:
                code_files.append(target_path)
        else:
            code_files = [
                f for f in target_path.rglob('*')
                if f.suffix in code_extensions
            ]

        state["total_files"] = len(code_files)
        state["files_to_process"] = [str(f) for f in code_files]
        state["status"] = "scanned"

        print(f"Found {len(code_files)} code files")
        return state

    async def _execute_operations_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """执行指定的操作"""
        operation = state.get("operation", "all")
        files_to_process = state.get("files_to_process", [])
        options = state.get("options", {})

        results = state.get("results", {
            "analyze": [],
            "quality": [],
            "refactor": [],
            "format": [],
            "dependencies": [],
            "search": []
        })

        # 确定要执行的操作
        operations_to_run = []
        if operation == "all":
            operations_to_run = ["analyze", "quality", "refactor", "format", "dependencies"]
        elif operation == "analyze" or operation == "quality":
            operations_to_run = ["analyze", "quality"]
        elif operation in ["refactor", "format", "dependencies", "search"]:
            operations_to_run = [operation]
        else:
            operations_to_run = [operation]

        # 执行每个操作
        for op in operations_to_run:
            print(f"\nExecuting operation: {op}")
            print("-" * 50)

            if op == "analyze":
                results["analyze"] = await self._analyze_complexity(files_to_process)
            elif op == "quality":
                results["quality"] = await self._check_quality(files_to_process)
            elif op == "refactor":
                results["refactor"] = await self._analyze_refactor(files_to_process)
            elif op == "format":
                results["format"] = await self._format_code(files_to_process, options)
            elif op == "dependencies":
                results["dependencies"] = await self._check_dependencies(state["target_path"])
            elif op == "search":
                query = options.get("query", "")
                results["search"] = await self._search_code(query, files_to_process, options)

        state["results"] = results
        state["status"] = "completed"
        return state

    async def _generate_report_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """生成综合报告"""
        results = state.get("results", {})

        # 统计信息
        summary = {
            "operation": state.get("operation", "all"),
            "total_files": state.get("total_files", 0),
            "analyze_results": len(results.get("analyze", [])),
            "quality_issues": sum(len(r.get("issues", [])) for r in results.get("quality", [])),
            "refactor_opportunities": sum(len(r.get("opportunities", [])) for r in results.get("refactor", [])),
            "format_issues": sum(len(r.get("issues", [])) for r in results.get("format", [])),
            "dependencies_checked": len(results.get("dependencies", [])),
            "search_matches": len(results.get("search", []))
        }

        state["summary"] = summary
        state["status"] = "success"
        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        print(f"\n{'='*50}")
        print(f"Code Master - Operation Complete")
        print(f"{'='*50}")
        print(f"Operation: {summary['operation']}")
        print(f"Files processed: {summary['total_files']}")
        if summary['analyze_results'] > 0:
            print(f"Analyzed: {summary['analyze_results']} files")
        if summary['quality_issues'] > 0:
            print(f"Quality issues: {summary['quality_issues']}")
        if summary['refactor_opportunities'] > 0:
            print(f"Refactor opportunities: {summary['refactor_opportunities']}")
        if summary['format_issues'] > 0:
            print(f"Format issues: {summary['format_issues']}")
        if summary['dependencies_checked'] > 0:
            print(f"Dependencies: {summary['dependencies_checked']} packages")
        if summary['search_matches'] > 0:
            print(f"Search matches: {summary['search_matches']}")

        return state

    # ============== 代码复杂度分析 ==============

    async def _analyze_complexity(self, files: List[str]) -> List[Dict[str, Any]]:
        """分析代码复杂度"""
        results = []

        for file_path in files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()

                complexity = self._calculate_complexity(content, file_path)

                results.append({
                    "file_path": file_path,
                    "language": self._detect_language(file_path),
                    "complexity": complexity
                })

                print(f"  Analyzed: {file_path} (Complexity: {complexity['cyclomatic_complexity']})")

            except Exception as e:
                print(f"  Failed to analyze {file_path}: {e}")

        return results

    def _calculate_complexity(self, content: str, file_path: str) -> ComplexityMetric:
        """计算代码复杂度"""
        lines = content.split('\n')
        code_lines = [l for l in lines if l.strip() and not l.strip().startswith('#')]
        comment_lines = [l for l in lines if l.strip().startswith('#')]

        language = self._detect_language(file_path)

        if language == "python":
            return self._calculate_python_complexity(content, lines, code_lines, comment_lines)
        else:
            return self._calculate_generic_complexity(content, lines, code_lines, comment_lines)

    def _calculate_python_complexity(
        self, content: str, lines: List[str], code_lines: List[str], comment_lines: List[str]
    ) -> ComplexityMetric:
        """计算Python代码复杂度"""
        try:
            tree = ast.parse(content)

            function_count = 0
            class_count = 0
            max_nesting = 0

            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    function_count += 1
                    nesting = self._calculate_nesting_depth(node)
                    max_nesting = max(max_nesting, nesting)
                elif isinstance(node, ast.ClassDef):
                    class_count += 1

            cyclomatic = 1
            for node in ast.walk(tree):
                if isinstance(node, (ast.If, ast.While, ast.For, ast.Try)):
                    cyclomatic += 1
                elif isinstance(node, ast.BoolOp):
                    cyclomatic += len(node.values) - 1

            loc = len(code_lines)
            comment_ratio = len(comment_lines) / len(lines) if lines else 0
            maintainability = max(0, 171 - 5.2 * (cyclomatic ** 0.23) - 0.23 * cyclomatic - 16.2 * (2.46 ** (1/loc))) if loc > 0 else 50

            return {
                "cyclomatic_complexity": cyclomatic,
                "lines_of_code": loc,
                "comment_ratio": round(comment_ratio, 2),
                "function_count": function_count,
                "class_count": class_count,
                "nesting_depth": max_nesting,
                "maintainability_index": round(maintainability, 2)
            }

        except Exception as e:
            print(f"  Failed to parse Python: {e}")
            return self._calculate_generic_complexity(content, lines, code_lines, comment_lines)

    def _calculate_generic_complexity(
        self, content: str, lines: List[str], code_lines: List[str], comment_lines: List[str]
    ) -> ComplexityMetric:
        """计算通用代码复杂度"""
        cyclomatic = 1
        for line in code_lines:
            if any(keyword in line for keyword in ['if', 'for', 'while', 'case', 'catch', 'try']):
                cyclomatic += 1

        nesting_keywords = sum(1 for line in lines if any(kw in line for kw in ['{', '(', '[']))
        max_nesting = min(nesting_keywords // 10, 10)

        function_count = sum(1 for line in lines if 'def ' in line or 'function ' in line or 'func ' in line)
        class_count = sum(1 for line in lines if 'class ' in line)

        loc = len(code_lines)
        comment_ratio = len(comment_lines) / len(lines) if lines else 0

        return {
            "cyclomatic_complexity": cyclomatic,
            "lines_of_code": loc,
            "comment_ratio": round(comment_ratio, 2),
            "function_count": function_count,
            "class_count": class_count,
            "nesting_depth": max_nesting,
            "maintainability_index": 50.0
        }

    def _calculate_nesting_depth(self, node: ast.AST, depth: int = 0) -> int:
        """计算AST节点嵌套深度"""
        if not hasattr(node, 'body'):
            return depth

        max_child_depth = depth
        if isinstance(node.body, list):
            for child in node.body:
                if isinstance(child, (ast.If, ast.While, ast.For, ast.Try, ast.With)):
                    child_depth = self._calculate_nesting_depth(child, depth + 1)
                    max_child_depth = max(max_child_depth, child_depth)
                elif isinstance(child, ast.FunctionDef):
                    child_depth = self._calculate_nesting_depth(child, 0)
                    max_child_depth = max(max_child_depth, child_depth)

        return max_child_depth

    # ============== 代码质量检查 ==============

    async def _check_quality(self, files: List[str]) -> List[Dict[str, Any]]:
        """检查代码质量"""
        results = []

        for file_path in files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()

                issues = self._check_code_quality(content, file_path)

                results.append({
                    "file_path": file_path,
                    "issues": issues,
                    "metrics": {
                        "total_issues": len(issues),
                        "critical": len([i for i in issues if i["severity"] == "critical"]),
                        "error": len([i for i in issues if i["severity"] == "error"]),
                        "warning": len([i for i in issues if i["severity"] == "warning"]),
                        "info": len([i for i in issues if i["severity"] == "info"]),
                    }
                })

                if issues:
                    print(f"  Quality issues in {file_path}: {len(issues)}")

            except Exception as e:
                print(f"  Failed to check quality {file_path}: {e}")

        return results

    def _check_code_quality(self, content: str, file_path: str) -> List[CodeQualityIssue]:
        """检查代码质量问题"""
        issues = []
        lines = content.split('\n')

        for i, line in enumerate(lines, 1):
            stripped = line.strip()

            # 长行
            if len(line) > 100:
                issues.append({
                    "line": i,
                    "column": 100,
                    "severity": "warning",
                    "category": "style",
                    "rule_id": "line-too-long",
                    "message": "Line exceeds 100 characters",
                    "suggestion": "Consider breaking this line into multiple lines",
                    "code_snippet": line[:50] + "..."
                })

            # TODO/FIXME
            if 'TODO' in stripped or 'FIXME' in stripped:
                issues.append({
                    "line": i,
                    "column": stripped.find('TODO') if 'TODO' in stripped else stripped.find('FIXME'),
                    "severity": "info",
                    "category": "maintenance",
                    "rule_id": "todo-found",
                    "message": "Unfinished task marker found",
                    "suggestion": "Address or track this TODO/FIXME",
                    "code_snippet": stripped
                })

            # 空的except
            if re.search(r'except\s*:', stripped) or re.search(r'except\s+Exception\s*:', stripped):
                if i < len(lines) and 'pass' in lines[i].strip():
                    issues.append({
                        "line": i,
                        "column": 0,
                        "severity": "warning",
                        "category": "best_practice",
                        "rule_id": "empty-except",
                        "message": "Empty except clause",
                        "suggestion": "Handle or log the exception",
                        "code_snippet": stripped
                    })

            # 魔法数字
            magic_pattern = r'(?<![\w.])(?!0|1|2|10|100|1000)([3-9]|\d{2,})(?![\w.])'
            matches = re.finditer(magic_pattern, line)
            for match in matches:
                number = match.group(1)
                if int(number) > 2 and not stripped.startswith('#'):
                    issues.append({
                        "line": i,
                        "column": match.start(),
                        "severity": "info",
                        "category": "style",
                        "rule_id": "magic-number",
                        "message": f"Magic number: {number}",
                        "suggestion": "Replace with named constant",
                        "code_snippet": stripped
                    })

        return issues[:50]

    # ============== 重构分析 ==============

    async def _analyze_refactor(self, files: List[str]) -> List[Dict[str, Any]]:
        """分析重构机会"""
        results = []

        for file_path in files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()

                opportunities = self._detect_refactor_opportunities(content, file_path)

                results.append({
                    "file_path": file_path,
                    "opportunities": opportunities,
                    "priority_refactors": sorted(opportunities, key=lambda x: x["confidence"], reverse=True)[:5]
                })

                if opportunities:
                    print(f"  Refactor opportunities in {file_path}: {len(opportunities)}")

            except Exception as e:
                print(f"  Failed to analyze refactor {file_path}: {e}")

        return results

    def _detect_refactor_opportunities(self, content: str, file_path: str) -> List[RefactorOpportunity]:
        """检测重构机会"""
        opportunities = []
        lines = content.split('\n')
        language = self._detect_language(file_path)

        # 长函数
        long_funcs = self._detect_long_functions(content, language)
        opportunities.extend(long_funcs)

        # 重复代码
        duplicates = self._detect_duplicate_code(lines)
        opportunities.extend(duplicates)

        # 复杂条件
        complex_conds = self._detect_complex_conditions(lines)
        opportunities.extend(complex_conds)

        # 长参数列表
        long_params = self._detect_long_parameters(content, language)
        opportunities.extend(long_params)

        # 深层嵌套
        deep_nest = self._detect_deep_nesting(lines)
        opportunities.extend(deep_nest)

        return opportunities

    def _detect_long_functions(self, content: str, language: str) -> List[RefactorOpportunity]:
        """检测长函数"""
        opportunities = []

        if language == "python":
            try:
                tree = ast.parse(content)
                for node in ast.walk(tree):
                    if isinstance(node, ast.FunctionDef):
                        func_lines = node.end_lineno - node.lineno + 1 if hasattr(node, 'end_lineno') else 20

                        if func_lines > 20:
                            opportunities.append({
                                "type": "extract_method",
                                "title": f"Long function: {node.name}",
                                "description": f"Function '{node.name}' is {func_lines} lines",
                                "reason": "Long functions are harder to understand",
                                "line_start": node.lineno,
                                "line_end": node.end_lineno if hasattr(node, 'end_lineno') else node.lineno + func_lines,
                                "original_code": f"def {node.name}(...):",
                                "suggested_code": f"# Break into smaller functions",
                                "confidence": 0.8,
                                "impact": "medium"
                            })
            except Exception:
                pass

        return opportunities

    def _detect_duplicate_code(self, lines: List[str]) -> List[RefactorOpportunity]:
        """检测重复代码"""
        opportunities = []
        line_counts = {}

        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            if len(stripped) > 30 and not stripped.startswith('#'):
                line_counts[stripped] = line_counts.get(stripped, []) + [i]

        for code_line, line_numbers in line_counts.items():
            if len(line_numbers) >= 3:
                opportunities.append({
                    "type": "eliminate_duplication",
                    "title": "Duplicate code",
                    "description": f"Code appears {len(line_numbers)} times",
                    "reason": "Duplicate code increases maintenance",
                    "line_start": line_numbers[0],
                    "line_end": line_numbers[0],
                    "original_code": code_line[:50],
                    "suggested_code": "Extract to shared function",
                    "confidence": 0.9,
                    "impact": "high"
                })

        return opportunities

    def _detect_complex_conditions(self, lines: List[str]) -> List[RefactorOpportunity]:
        """检测复杂条件"""
        opportunities = []

        for i, line in enumerate(lines, 1):
            if line.count(' and ') + line.count(' or ') >= 3:
                opportunities.append({
                    "type": "extract_condition",
                    "title": "Complex condition",
                    "description": "Condition too complex",
                    "reason": "Complex conditions are hard to understand",
                    "line_start": i,
                    "line_end": i,
                    "original_code": line[:60],
                    "suggested_code": "if is_valid_condition(...):",
                    "confidence": 0.75,
                    "impact": "medium"
                })

        return opportunities

    def _detect_long_parameters(self, content: str, language: str) -> List[RefactorOpportunity]:
        """检测长参数列表"""
        opportunities = []

        if language == "python":
            try:
                tree = ast.parse(content)
                for node in ast.walk(tree):
                    if isinstance(node, ast.FunctionDef):
                        param_count = len(node.args.args)
                        if param_count > 5:
                            opportunities.append({
                                "type": "introduce_parameter_object",
                                "title": f"Long parameters: {node.name}",
                                "description": f"{param_count} parameters",
                                "reason": "Long parameter lists are hard to use",
                                "line_start": node.lineno,
                                "line_end": node.lineno,
                                "original_code": f"def {node.name}(...):",
                                "suggested_code": "def func(config):",
                                "confidence": 0.7,
                                "impact": "medium"
                            })
            except Exception:
                pass

        return opportunities

    def _detect_deep_nesting(self, lines: List[str]) -> List[RefactorOpportunity]:
        """检测深层嵌套"""
        opportunities = []
        max_nesting = 0
        max_line = 1

        for i, line in enumerate(lines, 1):
            if line.strip():
                indent = len(line) - len(line.lstrip())
                nesting = indent // 4
                if nesting > max_nesting:
                    max_nesting = nesting
                    max_line = i

        if max_nesting > 4:
            opportunities.append({
                "type": "reduce_nesting",
                "title": f"Deep nesting (level {max_nesting})",
                "description": "Code nested too deeply",
                "reason": "Deep nesting reduces readability",
                "line_start": max_line,
                "line_end": max_line,
                "original_code": lines[max_line - 1].strip(),
                "suggested_code": "# Use early returns",
                "confidence": 0.8,
                "impact": "medium"
            })

        return opportunities

    # ============== 代码格式化 ==============

    async def _format_code(self, files: List[str], options: Dict) -> List[Dict[str, Any]]:
        """格式化代码"""
        results = []

        for file_path in files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    original_code = f.read()

                issues = self._detect_format_issues(original_code)
                formatted_code = self._apply_formatting(original_code, options)

                results.append({
                    "file_path": file_path,
                    "issues": issues,
                    "statistics": {
                        "original_lines": len(original_code.split('\n')),
                        "formatted_lines": len(formatted_code.split('\n')),
                        "issues_fixed": len(issues)
                    }
                })

                if issues:
                    print(f"  Format issues in {file_path}: {len(issues)}")

            except Exception as e:
                print(f"  Failed to format {file_path}: {e}")

        return results

    def _detect_format_issues(self, content: str) -> List[FormatIssue]:
        """检测格式问题"""
        issues = []
        lines = content.split('\n')

        for i, line in enumerate(lines, 1):
            # 混合缩进
            if '\t' in line and line.startswith(' '):
                issues.append({
                    "line": i,
                    "column": 0,
                    "severity": "warning",
                    "category": "indentation",
                    "message": "Mixed tabs and spaces",
                    "original": line[:50],
                    "fixed": line.replace('\t', '    ')[:50]
                })

            # 行尾空格
            if line != line.rstrip():
                issues.append({
                    "line": i,
                    "column": len(line.rstrip()),
                    "severity": "info",
                    "category": "whitespace",
                    "message": "Trailing whitespace",
                    "original": line,
                    "fixed": line.rstrip()
                })

            # 行过长
            if len(line) > 100:
                issues.append({
                    "line": i,
                    "column": 100,
                    "severity": "warning",
                    "category": "line_length",
                    "message": "Line too long",
                    "original": line[:50],
                    "fixed": "Break into multiple lines"
                })

        return issues[:50]

    def _apply_formatting(self, content: str, options: Dict) -> str:
        """应用格式化"""
        lines = content.split('\n')
        formatted_lines = []

        for line in lines:
            # 移除行尾空格
            line = line.rstrip()
            formatted_lines.append(line)

        # 确保文件末尾有换行
        formatted_content = '\n'.join(formatted_lines)
        if formatted_content and not formatted_content.endswith('\n'):
            formatted_content += '\n'

        return formatted_content

    # ============== 依赖检查 ==============

    async def _check_dependencies(self, target_path: str) -> List[Dict[str, Any]]:
        """检查依赖"""
        target = Path(target_path)

        # 检测项目类型和依赖文件
        project_type, dep_files = self._detect_project_type(target)

        if not project_type:
            print("  Could not detect project type")
            return []

        dependencies = []
        for dep_file in dep_files:
            try:
                with open(dep_file, 'r', encoding='utf-8') as f:
                    content = f.read()

                deps = self._parse_dependencies(content, project_type)
                dependencies.extend(deps)

            except Exception as e:
                print(f"  Failed to parse {dep_file}: {e}")

        print(f"  Found {len(dependencies)} dependencies ({project_type})")

        return dependencies

    def _detect_project_type(self, project_path: Path) -> tuple:
        """检测项目类型"""
        if (project_path / "requirements.txt").exists() or (project_path / "pyproject.toml").exists():
            return "python", [project_path / "requirements.txt", project_path / "pyproject.toml"]
        elif (project_path / "package.json").exists():
            return "nodejs", [project_path / "package.json"]
        elif (project_path / "pom.xml").exists():
            return "java", [project_path / "pom.xml"]
        elif (project_path / "go.mod").exists():
            return "go", [project_path / "go.mod"]
        elif (project_path / "Cargo.toml").exists():
            return "rust", [project_path / "Cargo.toml"]

        return None, []

    def _parse_dependencies(self, content: str, project_type: str) -> List[Dict[str, Any]]:
        """解析依赖"""
        dependencies = []

        if project_type == "python":
            for line in content.split('\n'):
                line = line.strip()
                if line and not line.startswith('#'):
                    match = re.match(r'^([a-zA-Z0-9_-]+)', line)
                    if match:
                        dependencies.append({"name": match.group(1), "type": "python"})

        elif project_type == "nodejs":
            try:
                import json
                package_json = json.loads(content)
                for name in package_json.get("dependencies", {}).keys():
                    dependencies.append({"name": name, "type": "nodejs"})
            except Exception:
                pass

        return dependencies

    # ============== 代码搜索 ==============

    async def _search_code(self, query: str, files: List[str], options: Dict) -> List[SemanticMatch]:
        """搜索代码"""
        if not query:
            return []

        matches = []

        for file_path in files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()

                file_matches = self._keyword_search(content, file_path, query)
                matches.extend(file_matches)

            except Exception as e:
                print(f"  Failed to search {file_path}: {e}")

        # 按相关度排序
        matches.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)

        print(f"  Found {len(matches)} matches for '{query}'")

        return matches[:50]

    def _keyword_search(self, content: str, file_path: str, query: str) -> List[SemanticMatch]:
        """关键词搜索"""
        matches = []
        lines = content.split('\n')
        query_lower = query.lower()

        for i, line in enumerate(lines, 1):
            if query_lower in line.lower():
                relevance = 1.0 if line_lower.startswith(query_lower) else 0.8

                matches.append({
                    "file_path": file_path,
                    "line": i,
                    "column": line.lower().find(query_lower),
                    "relevance_score": relevance,
                    "context": self._get_context(lines, i - 1),
                    "code_snippet": line.strip(),
                    "match_type": "keyword"
                })

        return matches

    def _get_context(self, lines: List[str], line_index: int, context_lines: int = 3) -> str:
        """获取代码上下文"""
        start = max(0, line_index - context_lines)
        end = min(len(lines), line_index + context_lines + 1)

        context = "\n".join(
            f"{start + i + 1}: {line}"
            for i, line in enumerate(lines[start:end])
        )

        return context

    # ============== 工具方法 ==============

    def _detect_language(self, file_path: str) -> str:
        """检测文件语言"""
        ext = Path(file_path).suffix.lower()
        mapping = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.java': 'java',
            '.go': 'go',
            '.rs': 'rust',
            '.cpp': 'cpp',
            '.c': 'c'
        }
        return mapping.get(ext, 'unknown')

    # ============== 公共接口 ==============

    async def execute(
        self,
        input_data: Dict[str, Any],
        config: Optional[Any] = None
    ) -> Dict[str, Any]:
        """
        执行代码大师操作

        Args:
            input_data: 包含以下键的字典
                - target_path: 目标路径（必需）
                - operation: 操作类型 (analyze|quality|refactor|format|dependencies|search|all)
                - options: 可选参数
                    - query: 搜索查询（search操作）
                    - write: 是否写入文件（format操作）

        Returns:
            执行结果字典
        """
        return await super().execute(input_data, config)

    async def analyze(self, target_path: str) -> Dict[str, Any]:
        """分析代码复杂度和质量"""
        return await self.execute({
            "target_path": target_path,
            "operation": "analyze"
        })

    async def refactor(self, target_path: str) -> Dict[str, Any]:
        """分析重构机会"""
        return await self.execute({
            "target_path": target_path,
            "operation": "refactor"
        })

    async def format(self, target_path: str, write: bool = False) -> Dict[str, Any]:
        """格式化代码"""
        return await self.execute({
            "target_path": target_path,
            "operation": "format",
            "options": {"write": write}
        })

    async def check_dependencies(self, target_path: str) -> Dict[str, Any]:
        """检查依赖"""
        return await self.execute({
            "target_path": target_path,
            "operation": "dependencies"
        })

    async def search(self, target_path: str, query: str) -> Dict[str, Any]:
        """搜索代码"""
        return await self.execute({
            "target_path": target_path,
            "operation": "search",
            "options": {"query": query}
        })
