"""
翻译助手 - 多语言处理智能体

合并功能：
- 多语言翻译 (translator)
- 查重检测 (plagiarism_checker)
- 可读性评分 (readability_scorer)
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
import re
from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType
from agents.shared.types import (
    TranslatorState,
    TranslationResult,
    PlagiarismResult,
    PlagiarismMatch,
    ReadabilityScore
)


class TranslatorAgent(BaseAgent):
    """
    翻译助手智能体

    支持的操作：
    - translate: 多语言翻译
    - plagiarism: 查重检测
    - readability: 可读性评分
    """

    # 简单的语言检测词典
    LANGUAGE_PATTERNS = {
        'zh': r'[\u4e00-\u9fff]',
        'en': r'[a-zA-Z]',
        'ja': r'[\u3040-\u309f\u30a0-\u30ff]',
        'ko': r'[\uac00-\ud7af]',
        'es': r'[áéíóúñü¿¡]',
        'fr': r'[àâäéèêëïîôùûüÿœç]',
        'de': r'[äöüß]'
    }

    def __init__(
        self,
        agent_id: str = "translator",
        name: str = "翻译助手",
        description: str = "提供翻译、查重和可读性分析功能"
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            agent_type=AgentType.CUSTOM
        )

    def build_graph(self) -> StateGraph:
        """构建工作流"""
        workflow = StateGraph(TranslatorState)

        workflow.add_node("route_operation", self._route_operation_node)
        workflow.add_node("translate", self._translate_node)
        workflow.add_node("check_plagiarism", self._check_plagiarism_node)
        workflow.add_node("score_readability", self._score_readability_node)

        workflow.set_entry_point("route_operation")

        # 根据操作类型路由
        workflow.add_conditional_edges(
            "route_operation",
            lambda state: state.get("operation", ""),
            {
                "translate": "translate",
                "plagiarism": "check_plagiarism",
                "readability": "score_readability"
            }
        )

        workflow.add_edge("translate", END)
        workflow.add_edge("check_plagiarism", END)
        workflow.add_edge("score_readability", END)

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

    async def _route_operation_node(self, state: TranslatorState) -> TranslatorState:
        """路由节点"""
        return state

    async def _translate_node(self, state: TranslatorState) -> TranslatorState:
        """执行翻译"""
        text = state.get("text", "")
        options = state.get("options", {})
        target_lang = options.get("target_lang", "en")

        try:
            # 检测源语言
            source_lang = self._detect_language(text)

            # 简单的翻译模拟（实际应调用翻译API）
            if source_lang == target_lang:
                target_text = text
                confidence = 1.0
            elif source_lang == 'zh' and target_lang == 'en':
                # 中译英模拟（简单替换示例词）
                target_text = self._simulate_translation(text, 'zh_to_en')
                confidence = 0.85
            elif source_lang == 'en' and target_lang == 'zh':
                # 英译中模拟
                target_text = self._simulate_translation(text, 'en_to_zh')
                confidence = 0.85
            else:
                target_text = f"[翻译模拟] {text[:100]}..."
                confidence = 0.70

            result: TranslationResult = {
                "source_text": text[:200],
                "target_text": target_text,
                "source_lang": source_lang,
                "target_lang": target_lang,
                "confidence": confidence
            }

            state["result"] = result
            state["status"] = "success"

            print(f"\n翻译完成:")
            print(f"源语言: {result['source_lang']}")
            print(f"目标语言: {result['target_lang']}")
            print(f"置信度: {result['confidence']}")
            print(f"\n原文: {result['source_text']}")
            print(f"译文: {result['target_text']}")

        except Exception as e:
            state["error"] = str(e)
            state["status"] = "error"

        return state

    def _detect_language(self, text: str) -> str:
        """简单的语言检测"""
        if not text:
            return 'unknown'

        scores = {}
        for lang, pattern in self.LANGUAGE_PATTERNS.items():
            matches = len(re.findall(pattern, text))
            scores[lang] = matches

        detected = max(scores.items(), key=lambda x: x[1])
        return detected[0] if detected[1] > 0 else 'en'

    def _simulate_translation(self, text: str, direction: str) -> str:
        """模拟翻译（仅演示用）"""
        # 实际应该调用翻译API
        if direction == 'zh_to_en':
            return f"[English Translation] {text}"
        else:
            return f"[中文翻译] {text}"

    async def _check_plagiarism_node(self, state: TranslatorState) -> TranslatorState:
        """查重检测"""
        text = state.get("text", "")
        options = state.get("options", {})
        threshold = options.get("threshold", 0.8)

        try:
            # 简单的查重模拟（基于句子相似度）
            # 实际应该与数据库或文档库进行对比
            sentences = re.split(r'[。！？.!?]', text)
            sentences = [s.strip() for s in sentences if len(s.strip()) > 10]

            # 模拟：随机标记一些句子为相似
            import random
            matches = []
            total_similarity = 0.0

            for i, sent in enumerate(sentences):
                # 模拟检测（实际应使用相似度算法）
                if len(sent) > 20:
                    sim = random.uniform(0.1, 0.95)
                    if sim > threshold:
                        match: PlagiarismMatch = {
                            "text": sent[:100],
                            "similarity": round(sim, 2),
                            "source": f"文档库-{i+1}"
                        }
                        matches.append(match)
                        total_similarity += sim

            avg_similarity = total_similarity / len(sentences) if sentences else 0

            result: PlagiarismResult = {
                "original_text": text[:200],
                "total_similarity": round(avg_similarity, 2),
                "matches": matches,
                "is_unique": len(matches) == 0
            }

            state["result"] = result
            state["status"] = "success"

            print(f"\n查重检测完成:")
            print(f"总相似度: {result['total_similarity']}")
            print(f"匹配数量: {len(result['matches'])}")
            print(f"是否原创: {'是' if result['is_unique'] else '否'}")

            if result['matches']:
                print(f"\n匹配内容预览:")
                for i, match in enumerate(result['matches'][:3], 1):
                    print(f"{i}. 相似度 {match['similarity']} - {match['source']}")
                    print(f"   {match['text']}...")

        except Exception as e:
            state["error"] = str(e)
            state["status"] = "error"

        return state

    async def _score_readability_node(self, state: TranslatorState) -> TranslatorState:
        """可读性评分"""
        text = state.get("text", "")

        try:
            # 分句
            sentences = re.split(r'[。！？.!?]', text)
            sentences = [s.strip() for s in sentences if s.strip()]

            # 分词
            words = re.findall(r'[\u4e00-\u9fff]+|[a-zA-Z]+', text)

            if not sentences or not words:
                flesch_score = 50.0
                avg_sentence_length = 0.0
                avg_syllables = 0.0
            else:
                # 计算平均句长
                avg_sentence_length = len(words) / len(sentences)

                # 估算音节数（英文）或字数（中文）
                if re.search(r'[\u4e00-\u9fff]', text):
                    # 中文：按字数
                    avg_syllables = 1.0
                else:
                    # 英文：简单估算
                    avg_syllables = sum(len(w) / 3 for w in words) / len(words)

                # Flesch Reading Ease（简化版）
                if re.search(r'[\u4e00-\u9fff]', text):
                    # 中文调整
                    flesch_score = 100 - avg_sentence_length * 1.5
                else:
                    # 英文公式：206.835 - 1.015(平均句长) - 84.6(平均音节)
                    flesch_score = 206.835 - (1.015 * avg_sentence_length) - (84.6 * avg_syllables)

                flesch_score = max(0, min(100, flesch_score))

            # 确定等级和难度
            if flesch_score >= 90:
                grade = "5年级"
                difficulty = "easy"
            elif flesch_score >= 60:
                grade = "8-9年级"
                difficulty = "moderate"
            elif flesch_score >= 30:
                grade = "高中"
                difficulty = "moderate"
            else:
                grade = "大学及以上"
                difficulty = "difficult"

            result: ReadabilityScore = {
                "flesch_score": round(flesch_score, 2),
                "flesch_grade": grade,
                "avg_sentence_length": round(avg_sentence_length, 2),
                "avg_syllables_per_word": round(avg_syllables, 2),
                "difficulty": difficulty
            }

            state["result"] = result
            state["status"] = "success"

            print(f"\n可读性评分完成:")
            print(f"Flesch得分: {result['flesch_score']}")
            print(f"阅读等级: {result['flesch_grade']}")
            print(f"难度: {result['difficulty']}")
            print(f"平均句长: {result['avg_sentence_length']} 词")

        except Exception as e:
            state["error"] = str(e)
            state["status"] = "error"

        return state

    async def process(
        self,
        operation: str,
        text: str,
        options: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        执行翻译相关操作

        Args:
            operation: 操作类型 (translate, plagiarism, readability)
            text: 待处理文本
            options: 可选参数

        Returns:
            处理结果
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
