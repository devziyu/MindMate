"""
数据验证器智能体

合并了以下智能体的功能：
- data_validator: 数据规则验证
- data_anonymizer: 数据脱敏

支持的操作：
- validate: 验证数据规则
- anonymize: 脱敏敏感数据
"""
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from pathlib import Path
import json
import re
import hashlib
import secrets
import aiofiles
from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType


class DataValidatorAgent(BaseAgent):
    """
    数据验证器智能体

    提供数据质量验证和敏感数据脱敏功能。
    """

    def __init__(
        self,
        agent_id: str = "data_validator",
        name: str = "数据验证器",
        description: str = "数据验证和脱敏"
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

        if operation == "validate":
            result = await self._validate(state)
        elif operation == "anonymize":
            result = await self._anonymize(state)
        else:
            result = {"error": f"不支持的操作: {operation}"}
            state["status"] = "error"

        state["result"] = result
        if "error" not in result:
            state["status"] = "completed"
        return state

    async def _validate(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """验证数据"""
        target_path = state.get("target_path", "")
        options = state.get("options", {})

        # 获取数据
        if target_path:
            async with aiofiles.open(target_path, 'r', encoding='utf-8') as f:
                content = await f.read()
            data = json.loads(content)
        else:
            data = options.get("data", [])

        rules = options.get("rules", [])

        try:
            validation_results = []
            total_score = 0
            max_score = 0

            for rule in rules:
                rule_type = rule.get("type", "")
                rule_name = rule.get("name", rule_type)

                if rule_type == "completeness":
                    result = self._check_completeness(data, rule)
                elif rule_type == "uniqueness":
                    result = self._check_uniqueness(data, rule)
                elif rule_type == "consistency":
                    result = self._check_consistency(data, rule)
                elif rule_type == "validity":
                    result = self._check_validity(data, rule)
                elif rule_type == "accuracy":
                    result = self._check_accuracy(data, rule)
                elif rule_type == "timeliness":
                    result = self._check_timeliness(data, rule)
                else:
                    result = {
                        "status": "skipped",
                        "message": f"未知规则类型: {rule_type}"
                    }

                result["rule"] = rule_name
                result["type"] = rule_type
                validation_results.append(result)

                # 计算得分
                if result.get("status") == "passed":
                    weight = rule.get("weight", 1)
                    total_score += weight
                max_score += rule.get("weight", 1)

            # 计算质量评分
            quality_score = (total_score / max_score * 100) if max_score > 0 else 0

            return {
                "operation": "validate",
                "total_records": len(data),
                "rules_executed": len(rules),
                "rules_passed": sum(1 for r in validation_results if r.get("status") == "passed"),
                "rules_failed": sum(1 for r in validation_results if r.get("status") == "failed"),
                "quality_score": round(quality_score, 2),
                "validation_results": validation_results
            }

        except Exception as e:
            return {"error": f"验证失败: {str(e)}"}

    def _check_completeness(self, data: List[Dict], rule: Dict) -> Dict[str, Any]:
        """检查完整性"""
        fields = rule.get("fields", [])
        missing_threshold = rule.get("threshold", 0.0)

        field_stats = {}
        for field in fields:
            missing_count = sum(1 for item in data if item.get(field) is None or item.get(field) == "")
            missing_rate = missing_count / len(data) if data else 0
            field_stats[field] = {
                "missing_count": missing_count,
                "missing_rate": round(missing_rate * 100, 2)
            }

        passed = all(
            stat["missing_rate"] <= missing_threshold * 100
            for stat in field_stats.values()
        )

        return {
            "status": "passed" if passed else "failed",
            "field_stats": field_stats
        }

    def _check_uniqueness(self, data: List[Dict], rule: Dict) -> Dict[str, Any]:
        """检查唯一性"""
        fields = rule.get("fields", [])

        duplicate_stats = {}
        for field in fields:
            values = [item.get(field) for item in data]
            unique_count = len(set(values))
            duplicate_count = len(values) - unique_count

            duplicate_stats[field] = {
                "unique_count": unique_count,
                "duplicate_count": duplicate_count
            }

        passed = all(stat["duplicate_count"] == 0 for stat in duplicate_stats.values())

        return {
            "status": "passed" if passed else "failed",
            "duplicate_stats": duplicate_stats
        }

    def _check_consistency(self, data: List[Dict], rule: Dict) -> Dict[str, Any]:
        """检查一致性"""
        comparisons = rule.get("comparisons", [])
        issues = []

        for comparison in comparisons:
            field1 = comparison.get("field1")
            field2 = comparison.get("field2")
            operator = comparison.get("operator", "==")

            for i, item in enumerate(data):
                val1 = item.get(field1)
                val2 = item.get(field2)

                try:
                    val1 = float(val1) if val1 is not None else 0
                    val2 = float(val2) if val2 is not None else 0

                    if operator == "==" and val1 != val2:
                        issues.append({"row": i, "fields": f"{field1} vs {field2}"})
                    elif operator == ">" and val1 <= val2:
                        issues.append({"row": i, "fields": f"{field1} vs {field2}"})
                    elif operator == "<" and val1 >= val2:
                        issues.append({"row": i, "fields": f"{field1} vs {field2}"})
                except (ValueError, TypeError):
                    pass

        passed = len(issues) == 0

        return {
            "status": "passed" if passed else "failed",
            "issues_count": len(issues),
            "issues": issues[:50]
        }

    def _check_validity(self, data: List[Dict], rule: Dict) -> Dict[str, Any]:
        """检查有效性"""
        field_rules = rule.get("field_rules", {})
        invalid_records = []

        for i, item in enumerate(data):
            for field, rules in field_rules.items():
                value = item.get(field)

                # 类型检查
                if "type" in rules:
                    expected_type = rules["type"]
                    if expected_type == "int" and not isinstance(value, int):
                        invalid_records.append({"row": i, "field": field})
                    elif expected_type == "str" and not isinstance(value, str):
                        invalid_records.append({"row": i, "field": field})

                # 范围检查
                if "min" in rules:
                    try:
                        if float(value) < rules["min"]:
                            invalid_records.append({"row": i, "field": field})
                    except (ValueError, TypeError):
                        pass

                if "max" in rules:
                    try:
                        if float(value) > rules["max"]:
                            invalid_records.append({"row": i, "field": field})
                    except (ValueError, TypeError):
                        pass

                # 正则检查
                if "pattern" in rules and value is not None:
                    if not re.match(rules["pattern"], str(value)):
                        invalid_records.append({"row": i, "field": field})

        passed = len(invalid_records) == 0

        return {
            "status": "passed" if passed else "failed",
            "invalid_count": len(invalid_records),
            "invalid_records": invalid_records[:100]
        }

    def _check_accuracy(self, data: List[Dict], rule: Dict) -> Dict[str, Any]:
        """检查准确性"""
        field_ranges = rule.get("field_ranges", {})
        suspicious = []

        for i, item in enumerate(data):
            for field, ranges in field_ranges.items():
                value = item.get(field)

                if "reasonable_min" in ranges:
                    try:
                        if float(value) < ranges["reasonable_min"]:
                            suspicious.append({"row": i, "field": field})
                    except (ValueError, TypeError):
                        pass

                if "reasonable_max" in ranges:
                    try:
                        if float(value) > ranges["reasonable_max"]:
                            suspicious.append({"row": i, "field": field})
                    except (ValueError, TypeError):
                        pass

        passed = len(suspicious) == 0

        return {
            "status": "passed" if passed else "warning",
            "suspicious_count": len(suspicious),
            "suspicious_records": suspicious[:50]
        }

    def _check_timeliness(self, data: List[Dict], rule: Dict) -> Dict[str, Any]:
        """检查时效性"""
        date_field = rule.get("date_field", "")
        max_age_days = rule.get("max_age_days", 0)

        stale_records = []
        cutoff_date = datetime.now() - timedelta(days=max_age_days)

        for i, item in enumerate(data):
            date_str = item.get(date_field)
            if date_str:
                try:
                    if isinstance(date_str, str):
                        record_date = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                    else:
                        record_date = date_str

                    if record_date < cutoff_date:
                        stale_records.append({"row": i, "field": date_field})
                except (ValueError, TypeError):
                    pass

        passed = len(stale_records) == 0

        return {
            "status": "passed" if passed else "warning",
            "stale_count": len(stale_records),
            "stale_records": stale_records[:50]
        }

    async def _anonymize(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """脱敏数据"""
        target_path = state.get("target_path", "")
        options = state.get("options", {})

        # 获取数据
        if target_path:
            async with aiofiles.open(target_path, 'r', encoding='utf-8') as f:
                content = await f.read()
            data = json.loads(content)
            output_path = options.get("output_path", target_path)
        else:
            data = options.get("data", [])
            output_path = options.get("output_path", "")

        # 获取脱敏规则
        field_rules = options.get("field_rules", {})

        try:
            anonymized_count = 0
            fields_anonymized = []

            for item in data:
                for field, method in field_rules.items():
                    if field not in item:
                        continue

                    original_value = item[field]

                    # 应用脱敏方法
                    if method == "mask":
                        item[field] = self._mask_value(original_value)
                    elif method == "hash":
                        item[field] = self._hash_value(original_value)
                    elif method == "tokenize":
                        item[field] = self._tokenize_value(original_value)
                    elif method == "email_mask":
                        item[field] = self._mask_email(original_value)
                    elif method == "phone_mask":
                        item[field] = self._mask_phone(original_value)
                    elif method == "id_card_mask":
                        item[field] = self._mask_id_card(original_value)
                    elif method == "name_mask":
                        item[field] = self._mask_name(original_value)
                    elif method == "address_mask":
                        item[field] = self._mask_address(original_value)

                    if field not in fields_anonymized:
                        fields_anonymized.append(field)
                    anonymized_count += 1

            # 保存结果
            if output_path:
                Path(output_path).parent.mkdir(parents=True, exist_ok=True)
                async with aiofiles.open(output_path, 'w', encoding='utf-8') as f:
                    await f.write(json.dumps(data, ensure_ascii=False, indent=2))

            return {
                "operation": "anonymize",
                "fields_anonymized": fields_anonymized,
                "anonymized_count": anonymized_count,
                "total_records": len(data)
            }

        except Exception as e:
            return {"error": f"脱敏失败: {str(e)}"}

    def _mask_value(self, value: Any) -> str:
        """通用掩码"""
        if not value:
            return value

        value_str = str(value)
        if len(value_str) <= 4:
            return "*" * len(value_str)

        return value_str[:2] + "*" * (len(value_str) - 4) + value_str[-2:]

    def _hash_value(self, value: Any) -> str:
        """哈希脱敏"""
        if not value:
            return value

        return hashlib.sha256(str(value).encode()).hexdigest()[:32]

    def _tokenize_value(self, value: Any) -> str:
        """令牌化"""
        if not value:
            return value

        seed = int(hashlib.sha256(str(value).encode()).hexdigest()[:8], 16)
        secrets.SystemRandom().seed(seed)
        token = secrets.token_hex(8)
        return f"TKN_{token.upper()}"

    def _mask_email(self, email: str) -> str:
        """邮箱脱敏"""
        if not email or '@' not in email:
            return email

        parts = email.split('@')
        username = parts[0]

        if len(username) > 2:
            masked_username = username[:2] + '*' * (len(username) - 2)
        else:
            masked_username = '*' * len(username)

        return f"{masked_username}@{parts[1]}"

    def _mask_phone(self, phone: str) -> str:
        """手机号脱敏"""
        if not phone:
            return phone

        phone_digits = re.sub(r'\D', '', phone)

        if len(phone_digits) == 11:
            return phone_digits[:3] + '****' + phone_digits[-4:]
        elif len(phone_digits) >= 7:
            return phone_digits[:3] + '*' * (len(phone_digits) - 7) + phone_digits[-4:]
        else:
            return '*' * len(phone_digits)

    def _mask_id_card(self, id_card: str) -> str:
        """身份证号脱敏"""
        if not id_card:
            return id_card

        id_card = re.sub(r'[^0-9Xx]', '', id_card)

        if len(id_card) == 18:
            return id_card[:6] + '********' + id_card[-4:]
        elif len(id_card) == 15:
            return id_card[:6] + '*****' + id_card[-3:]
        else:
            if len(id_card) > 6:
                return id_card[:3] + '*' * (len(id_card) - 6) + id_card[-3:]
            else:
                return '*' * len(id_card)

    def _mask_name(self, name: str) -> str:
        """姓名脱敏"""
        if not name:
            return name

        name = name.strip()

        if len(name) == 2:
            return name[0] + '*'
        elif len(name) == 3:
            return name[0] + '*' + name[2]
        elif len(name) > 3:
            return name[0] + '*' * (len(name) - 2) + name[-1]
        else:
            return '*'

    def _mask_address(self, address: str) -> str:
        """地址脱敏"""
        if not address:
            return address

        if len(address) > 10:
            return address[:10] + '***'
        else:
            keep_length = max(1, len(address) // 2)
            return address[:keep_length] + '*' * (len(address) - keep_length)

    async def _report_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """生成报告"""
        result = state.get("result", {})
        operation = state.get("operation", "")

        print(f"\n{'=' * 60}")
        print(f"数据验证报告 - {operation}")
        print(f"{'=' * 60}")

        if operation == "validate":
            print(f"总记录数: {result.get('total_records', 0)}")
            print(f"执行规则: {result.get('rules_executed', 0)}")
            print(f"通过: {result.get('rules_passed', 0)}")
            print(f"失败: {result.get('rules_failed', 0)}")
            print(f"质量评分: {result.get('quality_score', 0)}/100")

            validation_results = result.get("validation_results", [])
            for v in validation_results:
                status_icon = "✓" if v.get("status") == "passed" else "✗"
                print(f"  {status_icon} {v.get('rule')}: {v.get('status')}")

        elif operation == "anonymize":
            print(f"脱敏字段: {', '.join(result.get('fields_anonymized', []))}")
            print(f"处理记录: {result.get('anonymized_count', 0)} 项")
            print(f"总记录数: {result.get('total_records', 0)} 条")

        if "error" in result:
            print(f"\n错误: {result['error']}")
        elif state.get("errors"):
            print(f"\n错误: {len(state['errors'])}")

        print(f"{'=' * 60}\n")

        return state
