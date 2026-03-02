"""
文本分析器 - 文本处理智能体

合并功能：
- 文本摘要 (text_summarizer)
- 关键词提取 (keyword_extractor)
- 情感分析 (sentiment_analyzer)
- 文本分类 (text_classifier)
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
from collections import Counter
import re
from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType
from agents.shared.types import (
    TextAnalyzerState,
    TextSummaryResult,
    KeywordResult,
    SentimentResult,
    ClassificationResult
)


class TextAnalyzerAgent(BaseAgent):
    """
    文本分析器智能体

    支持的操作：
    - summarize: 生成文本摘要
    - keywords: 提取关键词
    - sentiment: 分析情感倾向
    - classify: 文本分类
    """

    # 简单的情感词典
    POSITIVE_WORDS = {
        '好', '优秀', '棒', '喜欢', '爱', '开心', '快乐', '幸福',
        '成功', '赞', '完美', '精彩', '出色', 'good', 'great', 'excellent',
        'love', 'like', 'happy', 'wonderful', 'amazing', 'perfect'
    }

    NEGATIVE_WORDS = {
        '坏', '差', '糟糕', '讨厌', '恨', '难过', '悲伤', '痛苦',
        '失败', '烂', '垃圾', '糟糕', 'bad', 'terrible', 'hate',
        'sad', 'awful', 'horrible', 'worst', 'fail'
    }

    # 简单的分类关键词
    CATEGORY_KEYWORDS = {
        '技术': {'技术', '代码', '编程', '开发', '系统', '软件', '算法', 'technology', 'code', 'programming'},
        '商业': {'商业', '经济', '市场', '销售', '投资', '利润', 'business', 'market', 'sales'},
        '教育': {'教育', '学习', '学校', '课程', '培训', 'education', 'learning', 'school'},
        '娱乐': {'娱乐', '电影', '音乐', '游戏', '娱乐', 'entertainment', 'movie', 'music'},
        '体育': {'体育', '运动', '比赛', '足球', '篮球', 'sports', 'game', 'match'}
    }

    def __init__(
        self,
        agent_id: str = "text_analyzer",
        name: str = "文本分析器",
        description: str = "提供文本摘要、关键词提取、情感分析和分类功能"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM
        )

    def build_graph(self) -> StateGraph:
        """构建工作流"""
        workflow = StateGraph(TextAnalyzerState)

        workflow.add_node("route_operation", self._route_operation_node)
        workflow.add_node("summarize", self._summarize_node)
        workflow.add_node("extract_keywords", self._extract_keywords_node)
        workflow.add_node("analyze_sentiment", self._analyze_sentiment_node)
        workflow.add_node("classify_text", self._classify_text_node)

        workflow.set_entry_point("route_operation")

        # 根据操作类型路由
        workflow.add_conditional_edges(
            "route_operation",
            lambda state: state.get("operation", ""),
            {
                "summarize": "summarize",
                "keywords": "extract_keywords",
                "sentiment": "analyze_sentiment",
                "classify": "classify_text"
            }
        )

        workflow.add_edge("summarize", END)
        workflow.add_edge("extract_keywords", END)
        workflow.add_edge("analyze_sentiment", END)
        workflow.add_edge("classify_text", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        return {
            "operation": "",
            "text": "",
            "options": {},
            "result": None,
            "status": "idle",
            "error": None
        }

    async def _route_operation_node(self, state: TextAnalyzerState) -> TextAnalyzerState:
        """路由节点 - 仅用于条件分支"""
        return state

    async def _summarize_node(self, state: TextAnalyzerState) -> TextAnalyzerState:
        """生成文本摘要"""
        text = state.get("text", "")
        options = state.get("options", {})
        max_sentences = options.get("max_sentences", 3)

        try:
            # 简单的提取式摘要：按句子分割，选择包含最多关键词的句子
            sentences = re.split(r'[。！？.!?]', text)
            sentences = [s.strip() for s in sentences if s.strip()]

            if len(sentences) <= max_sentences:
                summary = text
            else:
                # 计算每句的重要性（基于长度和关键词）
                sentence_scores = []
                for sent in sentences:
                    score = len(sent)  # 简单使用长度作为权重
                    sentence_scores.append((sent, score))

                # 选择得分最高的句子
                sentence_scores.sort(key=lambda x: x[1], reverse=True)
                top_sentences = [s[0] for s in sentence_scores[:max_sentences]]
                # 保持原始顺序
                summary = '。'.join([s for s in sentences if s in top_sentences])

            result: TextSummaryResult = {
                "summary": summary,
                "original_length": len(text),
                "summary_length": len(summary),
                "compression_ratio": round(len(summary) / len(text), 2) if text else 0
            }

            state["result"] = result
            state["status"] = "success"

            print(f"\n摘要生成完成:")
            print(f"原文长度: {result['original_length']} 字符")
            print(f"摘要长度: {result['summary_length']} 字符")
            print(f"压缩比: {result['compression_ratio']}")
            print(f"\n摘要内容:\n{result['summary']}")

        except Exception as e:
            state["error"] = str(e)
            state["status"] = "error"

        return state

    async def _extract_keywords_node(self, state: TextAnalyzerState) -> TextAnalyzerState:
        """提取关键词"""
        text = state.get("text", "")
        options = state.get("options", {})
        top_k = options.get("top_k", 10)
        min_length = options.get("min_length", 2)

        try:
            # 简单的关键词提取：分词和词频统计
            # 移除标点和特殊字符
            clean_text = re.sub(r'[^\w\s]', ' ', text)

            # 分词（简单按空格和中文词边界）
            words = re.findall(r'[\u4e00-\u9fff]+|[a-zA-Z]+', clean_text)

            # 过滤停用词和短词
            stopwords = {'的', '是', '在', '了', '和', '与', '或', '但', '如果',
                        'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been',
                        'and', 'or', 'but', 'if', 'when', 'where', 'what', 'how'}
            filtered_words = [w for w in words if len(w) >= min_length and w.lower() not in stopwords]

            # 统计词频
            word_counts = Counter(filtered_words)

            # 获取top-k
            total = sum(word_counts.values())
            results = []
            for word, count in word_counts.most_common(top_k):
                result: KeywordResult = {
                    "word": word,
                    "score": round(count / total, 4),
                    "count": count
                }
                results.append(result)

            state["result"] = {"keywords": results}
            state["status"] = "success"

            print(f"\n关键词提取完成 (Top {len(results)}):")
            for i, kw in enumerate(results, 1):
                print(f"{i}. {kw['word']} - 频次: {kw['count']}, 权重: {kw['score']}")

        except Exception as e:
            state["error"] = str(e)
            state["status"] = "error"

        return state

    async def _analyze_sentiment_node(self, state: TextAnalyzerState) -> TextAnalyzerState:
        """分析情感倾向"""
        text = state.get("text", "").lower()

        try:
            # 简单的情感词典匹配
            positive_count = sum(1 for word in self.POSITIVE_WORDS if word in text)
            negative_count = sum(1 for word in self.NEGATIVE_WORDS if word in text)

            total = positive_count + negative_count

            if total == 0:
                label = "neutral"
                confidence = 0.5
            elif positive_count > negative_count:
                label = "positive"
                confidence = positive_count / total
            else:
                label = "negative"
                confidence = negative_count / total

            result: SentimentResult = {
                "label": label,
                "score": round(positive_count - negative_count, 2),
                "confidence": round(confidence, 2)
            }

            state["result"] = result
            state["status"] = "success"

            print(f"\n情感分析完成:")
            print(f"倾向: {result['label']}")
            print(f"得分: {result['score']}")
            print(f"置信度: {result['confidence']}")

        except Exception as e:
            state["error"] = str(e)
            state["status"] = "error"

        return state

    async def _classify_text_node(self, state: TextAnalyzerState) -> TextAnalyzerState:
        """文本分类"""
        text = state.get("text", "").lower()

        try:
            # 基于关键词匹配的分类
            category_scores = {}

            for category, keywords in self.CATEGORY_KEYWORDS.items():
                score = sum(1 for kw in keywords if kw in text)
                if score > 0:
                    category_scores[category] = score

            if not category_scores:
                category = "其他"
                confidence = 0.0
                categories = [{"category": "其他", "probability": 1.0}]
            else:
                total = sum(category_scores.values())
                sorted_categories = sorted(category_scores.items(), key=lambda x: x[1], reverse=True)
                category = sorted_categories[0][0]
                confidence = round(sorted_categories[0][1] / total, 2)

                categories = [
                    {"category": cat, "probability": round(score / total, 2)}
                    for cat, score in sorted_categories
                ]

            result: ClassificationResult = {
                "category": category,
                "confidence": confidence,
                "categories": categories
            }

            state["result"] = result
            state["status"] = "success"

            print(f"\n文本分类完成:")
            print(f"主要类别: {result['category']}")
            print(f"置信度: {result['confidence']}")
            print("\n所有类别:")
            for cat in result['categories'][:5]:
                print(f"  - {cat['category']}: {cat['probability']}")

        except Exception as e:
            state["error"] = str(e)
            state["status"] = "error"

        return state

    async def analyze(
        self,
        operation: str,
        text: str,
        options: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        执行文本分析

        Args:
            operation: 操作类型 (summarize, keywords, sentiment, classify)
            text: 待分析文本
            options: 可选参数

        Returns:
            分析结果
        """
        input_data = {
            "operation": operation,
            "text": text,
            "options": options or {}
        }

        print("=" * 60)
        print(f"{self.name} - {operation.upper()}")
        print("=" * 60)
        print(f"文本长度: {len(text)} 字符")
        print("-" * 60)

        result = await self.execute(input_data)

        return result
