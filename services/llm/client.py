"""
LLM 客户端服务
提供统一的 LLM 调用接口，支持新闻分析和摘要生成
"""
import json
from typing import List, Dict, Any, Optional
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from config.settings import settings


class LLMClient:
    """LLM 客户端"""

    def __init__(self):
        """初始化 LLM 客户端"""
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            temperature=0.7,
            timeout=settings.timeout,
        )

    async def analyze_news(
        self,
        title: str,
        description: str
    ) -> Dict[str, Any]:
        """
        分析单条新闻

        Args:
            title: 新闻标题
            description: 新闻描述或摘要

        Returns:
            包含 summary, category, key_points, sentiment, importance 的字典
        """
        system_prompt = """你是一个专业的经济新闻分析助手。请分析给定的新闻内容，返回JSON格式的结果。

返回格式：
{
    "summary": "新闻摘要（50-100字）",
    "category": "新闻分类（如：宏观经济、金融市场、政策法规、产业发展、国际贸易等）",
    "key_points": ["要点1", "要点2", "要点3"],
    "sentiment": "情感倾向（正面/中性/负面）",
    "importance": 重要性评分（1-5分，5分最重要）
}"""

        user_prompt = f"""请分析以下经济新闻：

标题：{title}

内容：{description}

请以JSON格式返回分析结果。"""

        try:
            response = await self.llm.ainvoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt)
            ])

            content = response.content.strip()

            # 尝试解析 JSON，如果失败则返回默认值
            try:
                if content.startswith("```json"):
                    content = content[7:]
                if content.startswith("```"):
                    content = content[3:]
                if content.endswith("```"):
                    content = content[:-3]
                content = content.strip()

                return json.loads(content)
            except json.JSONDecodeError:
                # JSON 解析失败，返回基于内容的推断
                return self._fallback_analysis(title, description)

        except Exception as e:
            print(f"LLM分析失败: {e}")
            return self._fallback_analysis(title, description)

    def _fallback_analysis(self, title: str, description: str) -> Dict[str, Any]:
        """LLM 调用失败时的降级分析"""
        # 简单的关键词分析
        text = (title + " " + description).lower()

        categories = {
            "宏观经济": ["gdp", "通胀", "经济", "增长", "衰退", "就业"],
            "金融市场": ["股市", "债市", "汇率", "利率", "证券", "基金"],
            "政策法规": ["政策", "法规", "监管", "发布", "实施", "办法"],
            "产业发展": ["产业", "行业", "企业", "公司", "投资", "项目"],
            "国际贸易": ["贸易", "出口", "进口", "关税", "合作", "协议"],
        }

        category = "其他"
        for cat, keywords in categories.items():
            if any(kw in text for kw in keywords):
                category = cat
                break

        # 情感分析（简单版）
        positive_words = ["增长", "上涨", "利好", "突破", "创新高", "成功"]
        negative_words = ["下降", "下跌", "亏损", "危机", "衰退", "风险"]

        sentiment = "中性"
        if any(word in text for word in positive_words):
            sentiment = "正面"
        elif any(word in text for word in negative_words):
            sentiment = "负面"

        return {
            "summary": description[:100] if description else title,
            "category": category,
            "key_points": [title],
            "sentiment": sentiment,
            "importance": 2
        }

    async def generate_summary(
        self,
        analyses: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        生成整体摘要和热点话题

        Args:
            analyses: 新闻分析结果列表

        Returns:
            包含 summary 和 key_topics 的字典
        """
        if not analyses:
            return {"summary": "暂无新闻数据", "key_topics": []}

        # 构建摘要文本
        news_text = ""
        for i, analysis in enumerate(analyses[:20]):  # 最多取20条
            news_text += f"{i+1}. {analysis['title']}\n"
            news_text += f"分类: {analysis['category']}\n"
            if 'summary' in analysis:
                news_text += f"摘要: {analysis['summary']}\n"
            news_text += "\n"

        system_prompt = """你是一个专业的经济新闻摘要助手。请根据给定的多条新闻分析结果，生成整体摘要和热点话题。

返回格式（JSON）：
{
    "summary": "今日经济新闻整体摘要（200-300字）",
    "key_topics": ["热点话题1", "热点话题2", "热点话题3", "热点话题4", "热点话题5"]
}"""

        user_prompt = f"""请根据以下今日经济新闻分析结果，生成整体摘要和热点话题：

{news_text}

请以JSON格式返回结果。"""

        try:
            response = await self.llm.ainvoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt)
            ])

            content = response.content.strip()

            # 尝试解析 JSON
            try:
                if content.startswith("```json"):
                    content = content[7:]
                if content.startswith("```"):
                    content = content[3:]
                if content.endswith("```"):
                    content = content[:-3]
                content = content.strip()

                return json.loads(content)
            except json.JSONDecodeError:
                pass

        except Exception as e:
            print(f"生成摘要失败: {e}")

        # 降级处理：基于分类统计生成摘要
        return self._fallback_summary(analyses)

    def _fallback_summary(self, analyses: List[Dict[str, Any]]) -> Dict[str, Any]:
        """降级摘要生成"""
        # 统计分类
        category_count: Dict[str, int] = {}
        for analysis in analyses:
            cat = analysis.get("category", "其他")
            category_count[cat] = category_count.get(cat, 0) + 1

        # 按数量排序
        sorted_categories = sorted(
            category_count.items(),
            key=lambda x: x[1],
            reverse=True
        )

        # 生成摘要
        top_categories = sorted_categories[:3]
        summary_parts = []
        for cat, count in top_categories:
            summary_parts.append(f"{cat}相关新闻{count}条")

        summary = f"今日共收集{len(analyses)}条经济新闻，" + "、".join(summary_parts) + "。"

        # 热点话题（基于分类）
        key_topics = [cat for cat, _ in sorted_categories[:5]]
        if len(key_topics) < 5:
            key_topics.extend(["经济形势", "政策动向", "市场动态"][:5-len(key_topics)])

        return {
            "summary": summary,
            "key_topics": key_topics
        }


# 全局实例
llm_client = LLMClient()
