"""
报告生成节点
"""
from datetime import datetime
from pathlib import Path
from jinja2 import Environment, FileSystemLoader

from agents.economy_news.types import EconomyNewsState
from config.settings import settings


async def generate_html_report_node(state: EconomyNewsState) -> EconomyNewsState:
    """生成 HTML 报告"""
    report_data = state.get("report_data")

    if not report_data:
        state["status"] = "error"
        state["fetch_error"] = "没有可用的报告数据"
        return state

    print("正在生成 HTML 报告...")

    try:
        template_dir = Path(__file__).parent.parent.parent.parent / "templates"
        env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=True,
            extensions=['jinja2.ext.do']
        )

        template = env.get_template("report_template.html")
        html_content = template.render(
            report_data=report_data,
            generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )

        state["html_output"] = html_content
        state["status"] = "success"

    except Exception as e:
        state["status"] = "error"
        state["fetch_error"] = f"报告生成失败: {str(e)}"

    return state


async def save_report_node(state: EconomyNewsState) -> EconomyNewsState:
    """保存报告到文件"""
    html_content = state.get("html_output")

    if not html_content:
        state["status"] = "error"
        state["fetch_error"] = "没有可保存的 HTML 内容"
        return state

    try:
        output_dir = settings.ensure_output_dir()
        report_data = state.get("report_data", {})
        date_str = report_data.get("date", datetime.now().strftime("%Y-%m-%d"))
        filename = f"economy_report_{date_str}.html"
        output_path = output_dir / filename

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html_content)

        state["output_file"] = str(output_path)
        state["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"报告已保存到: {output_path}")

    except Exception as e:
        state["status"] = "error"
        state["fetch_error"] = f"文件保存失败: {str(e)}"

    return state
