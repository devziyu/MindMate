"""
Visualization Agent Node
可视化节点：将查询结果可视化
"""
import logging
from typing import Dict, Any, List, Optional
from collections import Counter

from agents.text_to_sql.types import TextToSQLState, VisualizationType

logger = logging.getLogger(__name__)


class VisualizationNode:
    """可视化节点"""

    def __init__(self):
        pass

    async def visualize(self, state: TextToSQLState) -> TextToSQLState:
        """
        生成可视化

        Args:
            state: 当前状态

        Returns:
            更新后的状态
        """
        execution_result = state.get("execution_result")

        if not execution_result:
            state["visualization_data"] = None
            return state

        try:
            columns = execution_result.get("columns", [])
            rows = execution_result.get("rows", [])

            # 自动判断可视化类型
            viz_type = self._determine_type(columns, rows)
            state["visualization_type"] = viz_type

            # 生成可视化数据
            if viz_type == VisualizationType.TABLE:
                state["visualization_data"] = self._table_viz(columns, rows)
            elif viz_type == VisualizationType.CHART_BAR:
                state["visualization_data"] = self._bar_chart_viz(columns, rows)
            elif viz_type == VisualizationType.CHART_PIE:
                state["visualization_data"] = self._pie_chart_viz(columns, rows)
            else:
                state["visualization_data"] = self._summary_viz(columns, rows)

            logger.info(f"Generated visualization: {viz_type.value}")

        except Exception as e:
            logger.error(f"Error generating visualization: {e}")
            state["visualization_data"] = self._table_viz(columns, rows)

        state["iterations"] = state.get("iterations", 0) + 1
        return state

    def _determine_type(self, columns: List[str], rows: List[List]) -> VisualizationType:
        """判断可视化类型"""

        if not rows or len(rows) == 0:
            return VisualizationType.SUMMARY

        # 单行单列的聚合结果
        if len(rows) == 1 and len(columns) <= 3:
            return VisualizationType.SUMMARY

        # 两列数据，第二列是数值
        if len(columns) == 2 and len(rows) > 1:
            # 检查第二列是否是数值
            try:
                for row in rows[:5]:
                    float(row[1])
                # 如果是少量数据，用饼图
                if len(rows) <= 10:
                    return VisualizationType.CHART_PIE
                else:
                    return VisualizationType.CHART_BAR
            except (ValueError, IndexError, TypeError):
                pass

        # 多列数据
        if len(columns) > 2 and len(rows) > 1:
            return VisualizationType.CHART_BAR

        # 默认表格
        return VisualizationType.TABLE

    def _table_viz(self, columns: List[str], rows: List[List]) -> Dict[str, Any]:
        """表格可视化"""
        return {
            "type": "table",
            "title": "查询结果",
            "headers": columns,
            "rows": rows,
            "row_count": len(rows),
            "column_count": len(columns)
        }

    def _bar_chart_viz(self, columns: List[str], rows: List[List]) -> Dict[str, Any]:
        """柱状图可视化"""
        # 第一列是标签，后续列是数值
        labels = [str(row[0]) for row in rows]

        datasets = []
        for i, col in enumerate(columns[1:], start=1):
            data = []
            for row in rows:
                try:
                    data.append(float(row[i]) if row[i] is not None else 0)
                except (ValueError, TypeError, IndexError):
                    data.append(0)

            datasets.append({
                "label": col,
                "data": data
            })

        return {
            "type": "bar_chart",
            "title": f"{columns[0]} vs {', '.join(columns[1:])}",
            "labels": labels,
            "datasets": datasets,
            "chart_config": {
                "responsive": True,
                "scales": {
                    "y": {"beginAtZero": True}
                }
            }
        }

    def _pie_chart_viz(self, columns: List[str], rows: List[List]) -> Dict[str, Any]:
        """饼图可视化"""
        labels = [str(row[0]) for row in rows]
        data = []
        for row in rows:
            try:
                data.append(float(row[1]) if row[1] is not None else 0)
            except (ValueError, TypeError):
                data.append(0)

        # 生成颜色
        colors = self._generate_colors(len(data))

        return {
            "type": "pie_chart",
            "title": f"{columns[0]} 分布",
            "labels": labels,
            "data": data,
            "chart_config": {
                "responsive": True,
                "colors": colors
            }
        }

    def _summary_viz(self, columns: List[str], rows: List[List]) -> Dict[str, Any]:
        """摘要可视化"""
        summary = {}

        for i, col in enumerate(columns):
            if rows and len(rows) > 0:
                summary[col] = rows[0][i]

        return {
            "type": "summary",
            "title": "查询摘要",
            "summary": summary,
            "row_count": len(rows),
            "column_count": len(columns)
        }

    def _generate_colors(self, count: int) -> List[str]:
        """生成颜色列表"""
        base_colors = [
            "#3498db", "#e74c3c", "#2ecc71", "#f39c12", "#9b59b6",
            "#1abc9c", "#e67e22", "#34495e", "#16a085", "#d35400"
        ]

        colors = []
        for i in range(count):
            colors.append(base_colors[i % len(base_colors)])

        return colors
