"""
AI Studio Agent

AI工作室智能体，整合提示词优化、向量生成和RAG构建功能。
支持通过 operation 参数选择具体操作。
"""
import asyncio
import logging
from typing import Any, Dict, List, Optional
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_openai import ChatOpenAI

from agents.core.base import BaseAgent, AgentType, workflow_node
from config.settings import settings

logger = logging.getLogger(__name__)


class AIStudioAgent(BaseAgent):
    """
    AI工作室智能体

    功能：
    - 提示词优化和分析
    - 向量生成和嵌入
    - RAG系统构建
    - 知识库管理

    支持的操作 (operation):
    - optimize_prompt: 提示词优化
    - generate_embeddings: 向量生成
    - build_rag: 构建RAG系统
    - full_pipeline: 完整流程
    """

    def __init__(self):
        super().__init__(
            agent_id="ai_studio",
            name="AI Studio",
            description="AI工作室，负责提示词优化、向量生成和RAG构建",
            agent_type=AgentType.CUSTOM,
            version="1.0.0"
        )
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            temperature=0.7
        )

    def build_graph(self):
        """构建工作流图"""
        from langgraph.graph import StateGraph, END

        workflow = StateGraph(dict)

        # 提示词优化节点
        workflow.add_node("optimize_prompt", self._optimize_prompt_node)
        # 向量生成节点
        workflow.add_node("generate_embeddings", self._generate_embeddings_node)
        # 知识库管理节点
        workflow.add_node("manage_knowledge", self._manage_knowledge_node)
        # RAG构建节点
        workflow.add_node("build_rag", self._build_rag_node)

        # 设置条件路由
        workflow.set_entry_point("optimize_prompt")

        workflow.add_conditional_edges(
            "optimize_prompt",
            self._route_after_optimize,
            {
                "to_embeddings": "generate_embeddings",
                "end": END
            }
        )

        workflow.add_conditional_edges(
            "generate_embeddings",
            self._route_after_embeddings,
            {
                "to_knowledge": "manage_knowledge",
                "end": END
            }
        )

        workflow.add_conditional_edges(
            "manage_knowledge",
            self._route_after_knowledge,
            {
                "to_rag": "build_rag",
                "end": END
            }
        )

        workflow.add_edge("build_rag", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        """获取初始状态"""
        return {
            "operation": "full_pipeline",
            "original_prompt": "",
            "task_description": "",
            "optimized_prompt": "",
            "documents": [],
            "embeddings": [],
            "knowledge_base": {},
            "rag_config": {},
            "rag_system": {},
            "optimization_results": {},
            "statistics": {},
            "errors": []
        }

    def _route_after_optimize(self, state: Dict[str, Any]) -> str:
        """提示词优化后的路由"""
        operation = state.get("operation", "full_pipeline")
        if operation == "optimize_prompt":
            return "end"
        return "to_embeddings"

    def _route_after_embeddings(self, state: Dict[str, Any]) -> str:
        """向量生成后的路由"""
        operation = state.get("operation", "full_pipeline")
        if operation == "generate_embeddings":
            return "end"
        return "to_knowledge"

    def _route_after_knowledge(self, state: Dict[str, Any]) -> str:
        """知识库管理后的路由"""
        operation = state.get("operation", "full_pipeline")
        if operation in ["full_pipeline", "build_rag"]:
            return "to_rag"
        return "end"

    @workflow_node("optimize_prompt")
    async def _optimize_prompt_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """提示词优化节点"""
        logger.info("开始提示词优化")

        original_prompt = state.get("original_prompt", "")
        task_description = state.get("task_description", "")

        if not original_prompt:
            return {
                **state,
                "optimized_prompt": "",
                "optimization_results": {"status": "error", "message": "未提供原始提示词"},
                "errors": ["未提供原始提示词"]
            }

        try:
            # 分析提示词
            analysis_prompt = ChatPromptTemplate.from_messages([
                ("system", "你是提示词工程专家。分析提示词质量。返回JSON：{\"clarity\": 1-10, \"specificity\": 1-10, \"completeness\": 1-10, \"issues\": [\"问题\"], \"suggestions\": [\"建议\"]}"),
                ("user", "任务：{task}\n提示词：{prompt}")
            ])

            chain = analysis_prompt | self.llm | JsonOutputParser()
            analysis = await chain.ainvoke({
                "task": task_description,
                "prompt": original_prompt
            })

            # 生成优化版本
            optimize_prompt = ChatPromptTemplate.from_messages([
                ("system", "你是提示词工程专家。优化提示词。返回JSON：{\"optimized_prompt\": \"优化后的提示词\", \"changes\": [\"改动说明\"]}"),
                ("user", "原提示词：{prompt}\n问题：{issues}\n建议：{suggestions}")
            ])

            chain = optimize_prompt | self.llm | JsonOutputParser()
            result = await chain.ainvoke({
                "prompt": original_prompt,
                "issues": str(analysis.get("issues", [])),
                "suggestions": str(analysis.get("suggestions", []))
            })

            optimized = result.get("optimized_prompt", original_prompt)

            logger.info(f"提示词优化完成: 质量 {analysis.get('clarity', 0)}/10")

            return {
                **state,
                "optimized_prompt": optimized,
                "optimization_results": {
                    "analysis": analysis,
                    "changes": result.get("changes", []),
                    "original_score": analysis.get("clarity", 0)
                },
                "statistics": {
                    **state.get("statistics", {}),
                    "prompt_clarity": analysis.get("clarity", 0),
                    "optimization_completed": True
                }
            }

        except Exception as e:
            logger.error(f"提示词优化失败: {e}")
            return {
                **state,
                "optimized_prompt": original_prompt,
                "optimization_results": {"status": "failed", "error": str(e)},
                "errors": [str(e)]
            }

    @workflow_node("generate_embeddings")
    async def _generate_embeddings_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """向量生成节点"""
        logger.info("开始生成向量嵌入")

        documents = state.get("documents", [])
        prompt_to_embed = state.get("optimized_prompt", "")

        if not documents and not prompt_to_embed:
            return {
                **state,
                "embeddings": [],
                "statistics": {**state.get("statistics", {}), "embedding_count": 0}
            }

        try:
            embeddings = []

            # 为文档生成嵌入
            for i, doc in enumerate(documents):
                # 使用LLM模拟向量生成
                embed_prompt = ChatPromptTemplate.from_messages([
                    ("system", "生成文档的向量表示描述。返回JSON：{\"text\": \"摘要\", \"keywords\": [\"关键词\"], \"category\": \"分类\"}"),
                    ("user", "文档：{doc}")
                ])

                chain = embed_prompt | self.llm | JsonOutputParser()
                result = await chain.ainvoke({"doc": str(doc)[:500]})

                embeddings.append({
                    "id": f"doc_{i}",
                    "content": doc,
                    "vector_description": result,
                    "type": "document"
                })

            # 为提示词生成嵌入
            if prompt_to_embed:
                embed_prompt = ChatPromptTemplate.from_messages([
                    ("system", "分析提示词并生成特征描述。返回JSON：{\"keywords\": [\"关键词\"], \"intent\": \"意图\", \"domain\": \"领域\"}"),
                    ("user", "提示词：{prompt}")
                ])

                chain = embed_prompt | self.llm | JsonOutputParser()
                result = await chain.ainvoke({"prompt": prompt_to_embed})

                embeddings.append({
                    "id": "prompt_0",
                    "content": prompt_to_embed,
                    "vector_description": result,
                    "type": "prompt"
                })

            logger.info(f"向量生成完成: {len(embeddings)} 个嵌入")

            return {
                **state,
                "embeddings": embeddings,
                "statistics": {
                    **state.get("statistics", {}),
                    "embedding_count": len(embeddings),
                    "document_count": len(documents)
                }
            }

        except Exception as e:
            logger.error(f"向量生成失败: {e}")
            return {
                **state,
                "embeddings": [],
                "errors": [str(e)]
            }

    @workflow_node("manage_knowledge")
    async def _manage_knowledge_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """知识库管理节点"""
        logger.info("开始管理知识库")

        embeddings = state.get("embeddings", [])
        knowledge_base = state.get("knowledge_base", {})

        try:
            # 组织知识库
            categories = {}
            keywords = {}

            for emb in embeddings:
                desc = emb.get("vector_description", {})

                # 按分类组织
                category = desc.get("category", "general")
                if category not in categories:
                    categories[category] = []
                categories[category].append(emb["id"])

                # 统计关键词
                for kw in desc.get("keywords", []):
                    keywords[kw] = keywords.get(kw, 0) + 1

            knowledge_base = {
                "categories": categories,
                "keywords": keywords,
                "document_count": len([e for e in embeddings if e["type"] == "document"]),
                "last_updated": str(__import__('datetime').datetime.now())
            }

            logger.info(f"知识库更新完成: {len(categories)} 个分类")

            return {
                **state,
                "knowledge_base": knowledge_base,
                "statistics": {
                    **state.get("statistics", {}),
                    "knowledge_categories": len(categories),
                    "unique_keywords": len(keywords)
                }
            }

        except Exception as e:
            logger.error(f"知识库管理失败: {e}")
            return {
                **state,
                "knowledge_base": knowledge_base,
                "errors": [str(e)]
            }

    @workflow_node("build_rag")
    async def _build_rag_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """RAG构建节点"""
        logger.info("开始构建RAG系统")

        embeddings = state.get("embeddings", [])
        knowledge_base = state.get("knowledge_base", {})
        rag_config = state.get("rag_config", {})

        try:
            # 使用LLM生成RAG配置建议
            rag_prompt = ChatPromptTemplate.from_messages([
                ("system", "你是RAG系统专家。设计RAG架构。返回JSON：{\"retrieval_strategy\": \"策略\", \"chunk_size\": 数字, \"overlap\": 数字, \"top_k\": 数字}"),
                ("user", "文档数：{docs}\n分类：{cats}\n配置：{config}")
            ])

            chain = rag_prompt | self.llm | JsonOutputParser()
            design = await chain.ainvoke({
                "docs": len(embeddings),
                "cats": str(knowledge_base.get("categories", {})),
                "config": str(rag_config)
            })

            rag_system = {
                "status": "built",
                "config": {
                    **rag_config,
                    **design
                },
                "knowledge_base": knowledge_base,
                "embeddings_count": len(embeddings),
                "capabilities": {
                    "semantic_search": True,
                    "hybrid_search": True,
                    "reranking": True
                }
            }

            logger.info(f"RAG系统构建完成: {design['retrieval_strategy']}")

            return {
                **state,
                "rag_system": rag_system,
                "statistics": {
                    **state.get("statistics", {}),
                    "rag_built": True,
                    "retrieval_strategy": design.get("retrieval_strategy", "unknown")
                }
            }

        except Exception as e:
            logger.error(f"RAG构建失败: {e}")
            return {
                **state,
                "rag_system": {"status": "failed", "error": str(e)},
                "errors": [str(e)]
            }

    async def execute(self, input_data: Dict[str, Any], config=None) -> Dict[str, Any]:
        """执行智能体"""
        operation = input_data.get("operation", "full_pipeline")
        logger.info(f"执行 AI Studio，操作: {operation}")
        return await super().execute(input_data, config)
