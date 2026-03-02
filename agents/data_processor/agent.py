"""
数据处理器智能体

合并了以下智能体的功能：
- csv_processor: CSV处理
- excel_processor: Excel处理
- json_validator: JSON验证
- data_cleaner: 数据清洗
- data_transformer: 数据转换
- data_merger: 数据合并

支持的操作：
- read_csv: 读取CSV文件
- write_csv: 写入CSV文件
- read_excel: 读取Excel文件
- write_excel: 写入Excel文件
- validate_json: 验证JSON格式
- clean_data: 清洗数据
- transform_data: 转换数据
- merge_data: 合并数据
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path
import csv
import json
import aiofiles
from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType


class DataProcessorAgent(BaseAgent):
    """
    数据处理器智能体

    提供CSV/Excel/JSON数据的读取、写入、清洗、转换和合并功能。
    """

    def __init__(
        self,
        agent_id: str = "data_processor",
        name: str = "数据处理器",
        description: str = "数据处理和转换"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM
        )

    def build_graph(self) -> StateGraph:
        """构建工作流"""
        workflow = StateGraph(dict)
        workflow.add_node("execute", self._execute_node)
        workflow.add_node("report", self._report_node)
        workflow.set_entry_point("execute")
        workflow.add_edge("execute", "report")
        workflow.add_edge("report", END)
        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        return {
            "operation": "",
            "target_path": "",
            "options": {},
            "status": "idle",
            "result": {},
            "errors": []
        }

    async def _execute_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """执行操作"""
        operation = state.get("operation", "")

        if operation == "read_csv":
            result = await self._read_csv(state)
        elif operation == "write_csv":
            result = await self._write_csv(state)
        elif operation == "read_excel":
            result = await self._read_excel(state)
        elif operation == "write_excel":
            result = await self._write_excel(state)
        elif operation == "validate_json":
            result = await self._validate_json(state)
        elif operation == "clean_data":
            result = await self._clean_data(state)
        elif operation == "transform_data":
            result = await self._transform_data(state)
        elif operation == "merge_data":
            result = await self._merge_data(state)
        else:
            result = {"error": f"不支持的操作: {operation}"}
            state["status"] = "error"

        state["result"] = result
        if "error" not in result:
            state["status"] = "completed"
        return state

    async def _read_csv(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """读取CSV文件"""
        target_path = state.get("target_path", "")
        options = state.get("options", {})

        encoding = options.get("encoding", "utf-8")
        delimiter = options.get("delimiter", ",")
        has_header = options.get("has_header", True)
        limit = options.get("limit", 0)

        try:
            async with aiofiles.open(target_path, 'r', encoding=encoding) as f:
                content = await f.read()

            lines = content.split('\n')
            reader = csv.reader(lines, delimiter=delimiter)

            data = []
            headers = []

            for i, row in enumerate(reader):
                if limit > 0 and i >= limit:
                    break

                if i == 0 and has_header:
                    headers = row
                else:
                    data.append(row)

            return {
                "operation": "read_csv",
                "headers": headers,
                "data": data,
                "row_count": len(data),
                "column_count": len(headers)
            }

        except Exception as e:
            return {"error": f"读取失败: {str(e)}"}

    async def _write_csv(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """写入CSV文件"""
        target_path = state.get("target_path", "")
        options = state.get("options", {})

        encoding = options.get("encoding", "utf-8")
        delimiter = options.get("delimiter", ",")
        headers = options.get("headers", [])
        data = options.get("data", [])

        try:
            Path(target_path).parent.mkdir(parents=True, exist_ok=True)

            async with aiofiles.open(target_path, 'w', encoding=encoding, newline='') as f:
                content = []
                if headers:
                    content.append(delimiter.join(headers))

                for row in data:
                    content.append(delimiter.join(str(field) for field in row))

                await f.write('\n'.join(content))

            return {
                "operation": "write_csv",
                "row_count": len(data),
                "column_count": len(headers) if headers else (len(data[0]) if data else 0)
            }

        except Exception as e:
            return {"error": f"写入失败: {str(e)}"}

    async def _read_excel(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """读取Excel文件"""
        target_path = state.get("target_path", "")
        options = state.get("options", {})

        sheet_name = options.get("sheet_name", 0)
        has_header = options.get("has_header", True)

        try:
            # 尝试导入openpyxl
            try:
                import openpyxl
            except ImportError:
                return {"error": "需要安装 openpyxl 库: pip install openpyxl"}

            wb = openpyxl.load_workbook(target_path, read_only=True)
            ws = wb[sheet_name] if isinstance(sheet_name, str) else wb.worksheets[sheet_name]

            data = []
            for row in ws.iter_rows(values_only=True):
                data.append([cell if cell is not None else "" for cell in row])

            headers = []
            if has_header and data:
                headers = list(data[0])
                data = data[1:]

            wb.close()

            return {
                "operation": "read_excel",
                "headers": headers,
                "data": data,
                "row_count": len(data),
                "column_count": len(headers)
            }

        except Exception as e:
            return {"error": f"读取失败: {str(e)}"}

    async def _write_excel(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """写入Excel文件"""
        target_path = state.get("target_path", "")
        options = state.get("options", {})

        sheet_name = options.get("sheet_name", "Sheet1")
        headers = options.get("headers", [])
        data = options.get("data", [])

        try:
            import openpyxl

            Path(target_path).parent.mkdir(parents=True, exist_ok=True)

            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = sheet_name

            # 写入表头
            if headers:
                ws.append(headers)

            # 写入数据
            for row in data:
                ws.append(row)

            wb.save(target_path)
            wb.close()

            return {
                "operation": "write_excel",
                "row_count": len(data),
                "column_count": len(headers) if headers else (len(data[0]) if data else 0)
            }

        except Exception as e:
            return {"error": f"写入失败: {str(e)}"}

    async def _validate_json(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """验证JSON格式"""
        target_path = state.get("target_path", "")
        options = state.get("options", {})

        schema = options.get("schema", None)

        try:
            async with aiofiles.open(target_path, 'r', encoding='utf-8') as f:
                content = await f.read()

            data = json.loads(content)

            # 如果提供了schema，进行验证
            errors = []
            if schema:
                errors = self._validate_schema(data, schema)

            return {
                "operation": "validate_json",
                "valid": len(errors) == 0,
                "errors": errors,
                "data": data
            }

        except json.JSONDecodeError as e:
            return {"error": f"JSON格式错误: {str(e)}"}
        except Exception as e:
            return {"error": f"验证失败: {str(e)}"}

    def _validate_schema(self, data: Any, schema: Dict) -> List[str]:
        """验证数据模式"""
        errors = []

        if not isinstance(data, dict):
            return ["数据不是对象类型"]

        required_fields = schema.get("required", [])
        for field in required_fields:
            if field not in data:
                errors.append(f"缺少必填字段: {field}")

        field_types = schema.get("types", {})
        for field, expected_type in field_types.items():
            if field in data:
                if expected_type == "int" and not isinstance(data[field], int):
                    errors.append(f"字段 {field} 应为整数")
                elif expected_type == "str" and not isinstance(data[field], str):
                    errors.append(f"字段 {field} 应为字符串")
                elif expected_type == "float" and not isinstance(data[field], (int, float)):
                    errors.append(f"字段 {field} 应为数值")

        return errors

    async def _clean_data(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """清洗数据"""
        target_path = state.get("target_path", "")
        options = state.get("options", {})

        # 从文件读取或直接使用提供的数据
        if target_path:
            async with aiofiles.open(target_path, 'r', encoding='utf-8') as f:
                content = await f.read()
            data = json.loads(content)
        else:
            data = options.get("data", [])

        # 清洗选项
        remove_empty = options.get("remove_empty", True)
        remove_duplicates = options.get("remove_duplicates", False)
        normalize_whitespace = options.get("normalize_whitespace", False)
        output_path = options.get("output_path", target_path)

        try:
            original_count = len(data)
            cleaned_data = []

            seen = set() if remove_duplicates else None

            for item in data:
                # 移除空项
                if remove_empty and not item:
                    continue

                # 移除重复项
                if remove_duplicates:
                    item_hash = json.dumps(item, sort_keys=True)
                    if item_hash in seen:
                        continue
                    seen.add(item_hash)

                # 规范化空白
                if normalize_whitespace and isinstance(item, dict):
                    item = {k: v.strip() if isinstance(v, str) else v for k, v in item.items()}

                cleaned_data.append(item)

            # 保存清洗后的数据
            if output_path:
                Path(output_path).parent.mkdir(parents=True, exist_ok=True)
                async with aiofiles.open(output_path, 'w', encoding='utf-8') as f:
                    await f.write(json.dumps(cleaned_data, ensure_ascii=False, indent=2))

            return {
                "operation": "clean_data",
                "original_count": original_count,
                "cleaned_count": len(cleaned_data),
                "removed_count": original_count - len(cleaned_data)
            }

        except Exception as e:
            return {"error": f"清洗失败: {str(e)}"}

    async def _transform_data(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """转换数据"""
        target_path = state.get("target_path", "")
        options = state.get("options", {})

        if target_path:
            async with aiofiles.open(target_path, 'r', encoding='utf-8') as f:
                content = await f.read()
            data = json.loads(content)
        else:
            data = options.get("data", [])

        # 转换规则
        transformations = options.get("transformations", [])
        output_path = options.get("output_path", target_path)

        try:
            transformed_data = []

            for item in data:
                new_item = item.copy() if isinstance(item, dict) else item

                for transform in transformations:
                    field = transform.get("field")
                    operation = transform.get("operation")

                    if isinstance(new_item, dict) and field in new_item:
                        value = new_item[field]

                        if operation == "upper":
                            new_item[field] = str(value).upper()
                        elif operation == "lower":
                            new_item[field] = str(value).lower()
                        elif operation == "strip":
                            new_item[field] = str(value).strip()
                        elif operation == "replace":
                            new_item[field] = str(value).replace(
                                transform.get("old", ""),
                                transform.get("new", "")
                            )
                        elif operation == "format":
                            new_item[field] = transform.get("template", "").format(value)
                        elif operation == "rename":
                            new_field = transform.get("new_name", field)
                            new_item[new_field] = new_item.pop(field)

                transformed_data.append(new_item)

            # 保存转换后的数据
            if output_path:
                Path(output_path).parent.mkdir(parents=True, exist_ok=True)
                async with aiofiles.open(output_path, 'w', encoding='utf-8') as f:
                    await f.write(json.dumps(transformed_data, ensure_ascii=False, indent=2))

            return {
                "operation": "transform_data",
                "transformed_count": len(transformed_data)
            }

        except Exception as e:
            return {"error": f"转换失败: {str(e)}"}

    async def _merge_data(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """合并数据"""
        options = state.get("options", {})

        sources = options.get("sources", [])
        merge_strategy = options.get("strategy", "append")  # append, merge, join
        key_field = options.get("key_field", "")
        output_path = options.get("output_path", "")

        try:
            all_data = []

            # 读取所有源文件
            for source in sources:
                if isinstance(source, str) and Path(source).exists():
                    async with aiofiles.open(source, 'r', encoding='utf-8') as f:
                        content = await f.read()
                    data = json.loads(content)
                    all_data.extend(data if isinstance(data, list) else [data])
                elif isinstance(source, list):
                    all_data.extend(source)

            # 执行合并
            if merge_strategy == "append":
                merged_data = all_data
            elif merge_strategy == "merge":
                # 基于key_field合并
                merged_map = {}
                for item in all_data:
                    if isinstance(item, dict) and key_field:
                        key = item.get(key_field)
                        if key not in merged_map:
                            merged_map[key] = item
                        else:
                            merged_map[key].update(item)
                merged_data = list(merged_map.values())
            elif merge_strategy == "join":
                # 基于key_field连接
                merged_map = {}
                for item in all_data:
                    if isinstance(item, dict) and key_field:
                        key = item.get(key_field)
                        if key in merged_map:
                            merged_map[key].update(item)
                        else:
                            merged_map[key] = item.copy()
                merged_data = list(merged_map.values())
            else:
                merged_data = all_data

            # 保存合并后的数据
            if output_path:
                Path(output_path).parent.mkdir(parents=True, exist_ok=True)
                async with aiofiles.open(output_path, 'w', encoding='utf-8') as f:
                    await f.write(json.dumps(merged_data, ensure_ascii=False, indent=2))

            return {
                "operation": "merge_data",
                "sources_count": len(sources),
                "merged_count": len(merged_data)
            }

        except Exception as e:
            return {"error": f"合并失败: {str(e)}"}

    async def _report_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """生成报告"""
        result = state.get("result", {})
        operation = state.get("operation", "")

        print(f"\n{'=' * 60}")
        print(f"数据处理报告 - {operation}")
        print(f"{'=' * 60}")

        if "row_count" in result:
            print(f"行数: {result['row_count']}")
        if "column_count" in result:
            print(f"列数: {result['column_count']}")
        if "cleaned_count" in result:
            print(f"原始记录: {result['original_count']}")
            print(f"清洗后: {result['cleaned_count']}")
            print(f"移除: {result['removed_count']}")
        if "transformed_count" in result:
            print(f"转换记录: {result['transformed_count']}")
        if "merged_count" in result:
            print(f"源文件: {result['sources_count']}")
            print(f"合并后: {result['merged_count']}")
        if "valid" in result:
            print(f"验证结果: {'通过' if result['valid'] else '失败'}")

        if "error" in result:
            print(f"\n错误: {result['error']}")
        elif state.get("errors"):
            print(f"\n错误: {len(state['errors'])}")

        print(f"{'=' * 60}\n")

        return state
