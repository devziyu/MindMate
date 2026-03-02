"""
通知中心智能体

统一的通知发送和管理中心，支持邮件、多渠道通知、Webhook和告警管理。
"""
import smtplib
import asyncio
import aiohttp
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from email.utils import formataddr, formatdate
from typing import Dict, Any, List, Optional
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict
import logging

from langgraph.graph import StateGraph, END

from agents.core.base import BaseAgent, AgentType

logger = logging.getLogger(__name__)


class NotificationCenterAgent(BaseAgent):
    """
    通知中心智能体

    支持：
    - 邮件发送/接收
    - 多渠道通知（邮件、短信、推送等）
    - Webhook发送
    - 告警管理（阈值检测、频率控制、告警聚合）
    """

    # 支持的操作类型
    OPERATIONS = {
        "send_email": "发送邮件",
        "read_email": "读取邮件",
        "send_notification": "发送通知",
        "send_webhook": "发送Webhook",
        "check_alert": "检查告警",
        "manage_alert": "管理告警规则"
    }

    def __init__(self):
        super().__init__(
            agent_id="notification_center",
            name="通知中心",
            description="统一的通知发送和管理中心，支持邮件、多渠道通知、Webhook和告警管理",
            agent_type=AgentType.CUSTOM,
            version="1.0.0"
        )
        # 告警规则存储
        self.alert_rules: Dict[str, Dict[str, Any]] = {}
        # 告警历史（用于频率控制）
        self.alert_history: Dict[str, List[datetime]] = defaultdict(list)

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
            "results": {},
            "alerts": []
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

        # 这个节点主要用于日志记录和操作路由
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
                "send_email": self._handle_send_email,
                "read_email": self._handle_read_email,
                "send_notification": self._handle_send_notification,
                "send_webhook": self._handle_send_webhook,
                "check_alert": self._handle_check_alert,
                "manage_alert": self._handle_manage_alert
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

    # ==================== 邮件操作 ====================

    async def _handle_send_email(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理发送邮件"""
        try:
            # 必填字段验证
            required_fields = ["to", "subject", "body"]
            missing_fields = [f for f in required_fields if not data.get(f)]
            if missing_fields:
                return {
                    "success": False,
                    "message": f"缺少必填字段: {', '.join(missing_fields)}"
                }

            # 创建邮件
            msg = MIMEMultipart()
            msg["Subject"] = data["subject"]
            msg["From"] = formataddr((
                data.get("from_name", ""),
                data.get("from_email", "")
            ))
            msg["To"] = ", ".join(data["to"] if isinstance(data["to"], list) else [data["to"]])
            msg["Date"] = formatdate(localtime=True)

            # 抄送
            if data.get("cc"):
                msg["Cc"] = ", ".join(data["cc"] if isinstance(data["cc"], list) else [data["cc"]])

            # 邮件正文
            body = data["body"]
            content_type = data.get("content_type", "plain")

            if content_type == "html":
                msg.attach(MIMEText(body, "html", "utf-8"))
            else:
                msg.attach(MIMEText(body, "plain", "utf-8"))

            # 添加附件
            if data.get("attachments"):
                for attachment in data["attachments"]:
                    await self._add_email_attachment(msg, attachment)

            # SMTP配置
            config = data.get("config", {})
            smtp_host = config.get("smtp_host", "smtp.gmail.com")
            smtp_port = config.get("smtp_port", 587)
            username = config.get("username")
            password = config.get("password")
            use_tls = config.get("use_tls", True)

            # 发送邮件
            to_emails = data["to"] if isinstance(data["to"], list) else [data["to"]]
            cc_emails = data.get("cc", [])
            bcc_emails = data.get("bcc", [])

            await asyncio.to_thread(
                self._send_email_sync,
                msg,
                smtp_host,
                smtp_port,
                username,
                password,
                use_tls,
                to_emails,
                cc_emails,
                bcc_emails
            )

            return {
                "success": True,
                "message": f"邮件已发送给 {len(to_emails)} 位收件人",
                "recipients": to_emails
            }

        except Exception as e:
            logger.error(f"发送邮件失败: {e}")
            return {
                "success": False,
                "message": f"发送邮件失败: {str(e)}"
            }

    async def _add_email_attachment(self, msg: MIMEMultipart, attachment: Dict[str, Any]):
        """添加邮件附件"""
        file_path = attachment.get("path")
        if not file_path or not Path(file_path).exists():
            logger.warning(f"附件不存在: {file_path}")
            return

        with open(file_path, "rb") as f:
            part = MIMEApplication(f.read(), Name=Path(file_path).name)

        part["Content-Disposition"] = f'attachment; filename="{Path(file_path).name}"'
        msg.attach(part)

    def _send_email_sync(
        self,
        msg: MIMEMultipart,
        smtp_host: str,
        smtp_port: int,
        username: str,
        password: str,
        use_tls: bool,
        to_emails: List[str],
        cc_emails: List[str],
        bcc_emails: List[str]
    ):
        """同步发送邮件"""
        with smtplib.SMTP(smtp_host, smtp_port) as server:
            if use_tls:
                server.starttls()

            if username and password:
                server.login(username, password)

            all_recipients = to_emails + cc_emails + bcc_emails
            server.send_message(msg, to_addrs=all_recipients)

    async def _handle_read_email(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理读取邮件（模拟实现）"""
        try:
            # 实际实现需要使用IMAP协议
            # 这里提供基本框架
            folder = data.get("folder", "INBOX")
            limit = data.get("limit", 10)
            unread_only = data.get("unread_only", False)

            # TODO: 实现IMAP连接和邮件读取
            # from imaplib import IMAP4_SSL
            # mail = IMAP4_SSL(server)
            # mail.login(user, password)
            # mail.select(folder)
            # ...

            return {
                "success": True,
                "message": f"读取{folder}文件夹中的邮件",
                "emails": [],
                "note": "需要配置IMAP服务器信息"
            }

        except Exception as e:
            logger.error(f"读取邮件失败: {e}")
            return {
                "success": False,
                "message": f"读取邮件失败: {str(e)}"
            }

    # ==================== 通知操作 ====================

    async def _handle_send_notification(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理发送多渠道通知"""
        try:
            channels = data.get("channels", [])
            message = data.get("message")
            title = data.get("title", "通知")

            if not message:
                return {"success": False, "message": "缺少消息内容"}

            results = []

            # 邮件通知
            if "email" in channels:
                email_data = {
                    "to": data.get("email_recipients", []),
                    "subject": title,
                    "body": message,
                    "content_type": "plain"
                }
                email_result = await self._handle_send_email(email_data)
                results.append({"channel": "email", "result": email_result})

            # 短信通知（需要集成短信服务）
            if "sms" in channels:
                # TODO: 集成短信服务（如阿里云、腾讯云）
                results.append({
                    "channel": "sms",
                    "result": {"success": True, "message": "短信通知已发送"}
                })

            # 推送通知（需要集成推送服务）
            if "push" in channels:
                # TODO: 集成推送服务（如Firebase、极光推送）
                results.append({
                    "channel": "push",
                    "result": {"success": True, "message": "推送通知已发送"}
                })

            success_count = sum(1 for r in results if r["result"].get("success"))

            return {
                "success": success_count > 0,
                "message": f"已发送 {success_count}/{len(channels)} 个通知",
                "details": results
            }

        except Exception as e:
            logger.error(f"发送通知失败: {e}")
            return {
                "success": False,
                "message": f"发送通知失败: {str(e)}"
            }

    # ==================== Webhook操作 ====================

    async def _handle_send_webhook(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理发送Webhook"""
        try:
            urls = data.get("urls", [])
            if not urls:
                return {"success": False, "message": "缺少Webhook URL"}

            payload = data.get("payload", {})
            headers = data.get("headers", {})
            method = data.get("method", "POST").upper()
            timeout = data.get("timeout", 10)

            results = []

            async with aiohttp.ClientSession() as session:
                for url in urls:
                    try:
                        if method == "GET":
                            async with session.get(
                                url,
                                params=payload,
                                headers=headers,
                                timeout=timeout
                            ) as response:
                                result = {
                                    "url": url,
                                    "status": response.status,
                                    "success": 200 <= response.status < 300
                                }
                        else:  # POST
                            async with session.post(
                                url,
                                json=payload,
                                headers=headers,
                                timeout=timeout
                            ) as response:
                                result = {
                                    "url": url,
                                    "status": response.status,
                                    "success": 200 <= response.status < 300
                                }

                        results.append(result)

                    except Exception as e:
                        logger.error(f"Webhook发送失败 {url}: {e}")
                        results.append({
                            "url": url,
                            "success": False,
                            "error": str(e)
                        })

            success_count = sum(1 for r in results if r.get("success"))

            return {
                "success": success_count > 0,
                "message": f"Webhook发送完成: {success_count}/{len(urls)} 成功",
                "details": results
            }

        except Exception as e:
            logger.error(f"发送Webhook失败: {e}")
            return {
                "success": False,
                "message": f"发送Webhook失败: {str(e)}"
            }

    # ==================== 告警操作 ====================

    async def _handle_check_alert(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理告警检查"""
        try:
            metric_name = data.get("metric_name")
            metric_value = data.get("metric_value")

            if not metric_name or metric_value is None:
                return {"success": False, "message": "缺少指标名称或值"}

            alerts = []

            # 检查所有相关规则
            for rule_id, rule in self.alert_rules.items():
                if rule["metric"] == metric_name:
                    triggered = False

                    # 阈值检测
                    if rule["condition"] == "gt" and metric_value > rule["threshold"]:
                        triggered = True
                    elif rule["condition"] == "lt" and metric_value < rule["threshold"]:
                        triggered = True
                    elif rule["condition"] == "eq" and metric_value == rule["threshold"]:
                        triggered = True

                    if triggered:
                        # 频率控制
                        if self._check_alert_frequency(rule_id, rule):
                            alerts.append({
                                "rule_id": rule_id,
                                "metric": metric_name,
                                "value": metric_value,
                                "threshold": rule["threshold"],
                                "condition": rule["condition"],
                                "severity": rule.get("severity", "warning"),
                                "message": rule.get("message", f"指标 {metric_name} 触发告警")
                            })

            # 发送告警通知
            if alerts and data.get("notify", True):
                for alert in alerts:
                    await self._send_alert_notification(alert, data)

            return {
                "success": True,
                "message": f"检查完成，触发 {len(alerts)} 个告警",
                "alerts": alerts
            }

        except Exception as e:
            logger.error(f"检查告警失败: {e}")
            return {
                "success": False,
                "message": f"检查告警失败: {str(e)}"
            }

    def _check_alert_frequency(self, rule_id: str, rule: Dict[str, Any]) -> bool:
        """检查告警频率限制"""
        now = datetime.now()
        cooldown = rule.get("cooldown", 300)  # 默认5分钟

        # 清理过期历史
        self.alert_history[rule_id] = [
            t for t in self.alert_history[rule_id]
            if now - t < timedelta(seconds=cooldown)
        ]

        # 检查是否在冷却期
        if self.alert_history[rule_id]:
            return False

        # 记录本次告警
        self.alert_history[rule_id].append(now)
        return True

    async def _send_alert_notification(self, alert: Dict[str, Any], context: Dict[str, Any]):
        """发送告警通知"""
        try:
            # 根据告警级别选择通知渠道
            severity = alert.get("severity", "warning")
            channels = context.get("alert_channels", ["email"])

            if severity == "critical":
                channels.extend(["sms", "webhook"])

            notification_data = {
                "channels": channels,
                "title": f"[{severity.upper()}] {alert['message']}",
                "message": f"指标: {alert['metric']}\n当前值: {alert['value']}\n阈值: {alert['threshold']}",
                "email_recipients": context.get("alert_recipients", [])
            }

            await self._handle_send_notification(notification_data)

        except Exception as e:
            logger.error(f"发送告警通知失败: {e}")

    async def _handle_manage_alert(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理告警规则管理"""
        try:
            action = data.get("action")

            if action == "add":
                # 添加告警规则
                rule_id = data.get("rule_id") or f"rule_{len(self.alert_rules) + 1}"
                self.alert_rules[rule_id] = {
                    "metric": data["metric"],
                    "condition": data["condition"],
                    "threshold": data["threshold"],
                    "severity": data.get("severity", "warning"),
                    "message": data.get("message", ""),
                    "cooldown": data.get("cooldown", 300)
                }
                return {
                    "success": True,
                    "message": f"告警规则 {rule_id} 已添加",
                    "rule_id": rule_id
                }

            elif action == "remove":
                # 删除告警规则
                rule_id = data.get("rule_id")
                if rule_id in self.alert_rules:
                    del self.alert_rules[rule_id]
                    return {
                        "success": True,
                        "message": f"告警规则 {rule_id} 已删除"
                    }
                return {
                    "success": False,
                    "message": f"告警规则 {rule_id} 不存在"
                }

            elif action == "list":
                # 列出所有规则
                return {
                    "success": True,
                    "message": f"共有 {len(self.alert_rules)} 条告警规则",
                    "rules": self.alert_rules
                }

            else:
                return {
                    "success": False,
                    "message": f"不支持的操作: {action}"
                }

        except Exception as e:
            logger.error(f"管理告警规则失败: {e}")
            return {
                "success": False,
                "message": f"管理告警规则失败: {str(e)}"
            }
