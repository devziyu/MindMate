"""
文件搜索智能体

快速搜索文件和代码内容，支持多种搜索模式。
"""
from typing import Dict, Any, List, Optional, TypedDict
from datetime import datetime
from pathlib import Path
from langgraph.graph import StateGraph, END
import re

from agents.core import BaseAgent, AgentType


class SearchResult(TypedDict):
    """搜索结果"""
    file_path: str
    line: Optional[int]
    column: Optional[int]
    context: str
    match_type: str


class CodeAnalysisState(TypedDict):
    """代码分析状态"""
    target_path: str
    options: Dict[str, Any]
    files_processed: int
    total_files: int
    results: List[Dict[str, Any]]
    start_time: str
    end_time: Optional[str]
    status: str
    error: Optional[str]


class FileSearchAgent(BaseAgent):
    """
    文件搜索智能体

    功能：
    - 按文件名搜索
    - 按内容搜索
    - 正则表达式搜索
    - 显示上下文
    """

    def __init__(
        self,
        agent_id: str = "file_search",
        name: str = "文件搜索智能体",
        description: str = "搜索文件和代码内容"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM
        )

    def build_graph(self) -> StateGraph:
        """构建搜索工作流"""
        workflow = StateGraph(CodeAnalysisState)

        workflow.add_node("search", self._search_node)
        workflow.add_node("format_results", self._format_results_node)

        workflow.set_entry_point("search")
        workflow.add_edge("search", "format_results")
        workflow.add_edge("format_results", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        return {
            "target_path": "",
            "options": {},
            "files_processed": 0,
            "total_files": 0,
            "results": [],
            "start_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "end_time": None,
            "status": "idle",
            "error": None
        }

    async def _search_node(self, state: CodeAnalysisState) -> CodeAnalysisState:
        """执行搜索"""
        target_path = Path(state.get("target_path", "."))
        options = state.get("options", {})

        query = options.get("query", "")
        search_type = options.get("type", "content")  # name, content, regex
        file_pattern = options.get("pattern", "*")
        case_sensitive = options.get("case_sensitive", False)
        context_lines = options.get("context", 2)

        if not query:
            state["error"] = "Query is required"
            state["status"] = "error"
            return state

        results = []

        try:
            if search_type == "name":
                results = self._search_by_name(target_path, query, file_pattern)
            elif search_type == "regex":
                results = self._search_by_regex(target_path, query, file_pattern, context_lines, case_sensitive)
            else:  # content
                results = self._search_by_content(target_path, query, file_pattern, context_lines, case_sensitive)

            state["results"] = results
            state["total_files"] = len(results)
            state["status"] = "searched"

            print(f"Found {len(results)} results")

        except Exception as e:
            state["error"] = str(e)
            state["status"] = "error"

        return state

    def _search_by_name(self, root_path: Path, query: str, pattern: str) -> List[SearchResult]:
        """按文件名搜索"""
        results = []
        query_lower = query.lower()

        for file_path in root_path.rglob(pattern):
            if file_path.is_file():
                if query_lower in file_path.name.lower():
                    results.append({
                        "file_path": str(file_path),
                        "line": 0,
                        "column": 0,
                        "context": file_path.name,
                        "match_type": "name"
                    })

        return results

    def _search_by_content(
        self,
        root_path: Path,
        query: str,
        pattern: str,
        context_lines: int,
        case_sensitive: bool
    ) -> List[SearchResult]:
        """按内容搜索"""
        results = []
        search_query = query if case_sensitive else query.lower()

        for file_path in root_path.rglob(pattern):
            if file_path.is_file():
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        lines = f.readlines()

                    for i, line in enumerate(lines, 1):
                        content = line if case_sensitive else line.lower()
                        if search_query in content:
                            # 获取上下文
                            start = max(0, i - context_lines - 1)
                            end = min(len(lines), i + context_lines)
                            context_lines_list = lines[start:end]

                            results.append({
                                "file_path": str(file_path),
                                "line": i,
                                "column": content.find(search_query) if case_sensitive else line.lower().find(search_query),
                                "context": "".join(context_lines_list).strip(),
                                "match_type": "content"
                            })

                except (UnicodeDecodeError, PermissionError):
                    continue

        return results

    def _search_by_regex(
        self,
        root_path: Path,
        pattern: str,
        file_pattern: str,
        context_lines: int,
        case_sensitive: bool
    ) -> List[SearchResult]:
        """正则表达式搜索"""
        results = []

        flags = 0 if case_sensitive else re.IGNORECASE

        try:
            regex = re.compile(pattern, flags)
        except re.error as e:
            print(f"Invalid regex pattern: {e}")
            return results

        for file_path in root_path.rglob(file_pattern):
            if file_path.is_file():
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        lines = f.readlines()

                    for i, line in enumerate(lines, 1):
                        if regex.search(line):
                            start = max(0, i - context_lines - 1)
                            end = min(len(lines), i + context_lines)
                            context_lines_list = lines[start:end]

                            results.append({
                                "file_path": str(file_path),
                                "line": i,
                                "column": 0,
                                "context": "".join(context_lines_list).strip(),
                                "match_type": "regex"
                            })

                except (UnicodeDecodeError, PermissionError):
                    continue

        return results

    async def _format_results_node(self, state: CodeAnalysisState) -> CodeAnalysisState:
        """格式化搜索结果"""
        results = state.get("results", [])

        for i, result in enumerate(results[:20], 1):  # 限制显示数量
            file_path = result["file_path"]
            line = result["line"]
            context = result.get("context", "")

            print(f"\n[{i}] {file_path}:{line}")
            if context:
                print(f"   {context[:200]}")

        if len(results) > 20:
            print(f"\n... and {len(results) - 20} more results")

        state["status"] = "success"
        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        return state

    async def search(
        self,
        target_path: str,
        query: str,
        search_type: str = "content",
        options: Dict = None
    ) -> Dict[str, Any]:
        """执行搜索"""
        input_data = {
            "target_path": target_path,
            "options": {
                "query": query,
                "type": search_type,
                **(options or {})
            }
        }

        print("=" * 50)
        print(f"{self.name}")
        print("=" * 50)
        print(f"Path: {target_path}")
        print(f"Query: {query}")
        print(f"Type: {search_type}")
        print("-" * 50)

        result = await self.execute(input_data)

        return result
