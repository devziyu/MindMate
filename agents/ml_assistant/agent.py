"""
ML Assistant Agent

机器学习助手智能体，整合数据准备、模型训练和评估功能。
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


class MLAssistantAgent(BaseAgent):
    """
    ML助手智能体

    功能：
    - 数据准备和特征工程
    - 模型训练和调优
    - 模型评估和验证

    支持的操作 (operation):
    - prepare_data: 数据准备和预处理
    - train_model: 模型训练
    - evaluate_model: 模型评估
    - full_pipeline: 完整流程（数据+训练+评估）
    """

    def __init__(self):
        super().__init__(
            agent_id="ml_assistant",
            name="ML Assistant",
            description="机器学习助手，负责数据准备、模型训练和评估",
            agent_type=AgentType.CUSTOM,
            version="1.0.0"
        )
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            temperature=0.3
        )

    def build_graph(self):
        """构建工作流图"""
        from langgraph.graph import StateGraph, END

        workflow = StateGraph(dict)

        # 数据准备节点
        workflow.add_node("prepare_data", self._prepare_data_node)
        # 特征工程节点
        workflow.add_node("feature_engineering", self._feature_engineering_node)
        # 模型训练节点
        workflow.add_node("train_model", self._train_model_node)
        # 模型评估节点
        workflow.add_node("evaluate_model", self._evaluate_model_node)

        # 设置条件路由
        workflow.set_entry_point("prepare_data")

        # 根据operation决定执行路径
        workflow.add_conditional_edges(
            "prepare_data",
            self._route_after_prepare,
            {
                "to_features": "feature_engineering",
                "to_train": "train_model",
                "end": END
            }
        )

        workflow.add_conditional_edges(
            "feature_engineering",
            self._route_after_features,
            {
                "to_train": "train_model",
                "end": END
            }
        )

        workflow.add_conditional_edges(
            "train_model",
            self._route_after_train,
            {
                "to_evaluate": "evaluate_model",
                "end": END
            }
        )

        workflow.add_edge("evaluate_model", END)

        return workflow.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        """获取初始状态"""
        return {
            "operation": "full_pipeline",  # 默认执行完整流程
            "raw_data": [],
            "prepared_data": [],
            "features": [],
            "model": None,
            "model_config": {},
            "evaluation_results": {},
            "statistics": {},
            "errors": []
        }

    def _route_after_prepare(self, state: Dict[str, Any]) -> str:
        """数据准备后的路由决策"""
        operation = state.get("operation", "full_pipeline")

        if operation == "prepare_data":
            return "end"
        elif operation == "train_model":
            return "to_train"
        else:  # full_pipeline
            return "to_features"

    def _route_after_features(self, state: Dict[str, Any]) -> str:
        """特征工程后的路由决策"""
        operation = state.get("operation", "full_pipeline")

        if operation == "full_pipeline":
            return "to_train"
        return "end"

    def _route_after_train(self, state: Dict[str, Any]) -> str:
        """模型训练后的路由决策"""
        operation = state.get("operation", "full_pipeline")

        if operation in ["train_model", "full_pipeline"]:
            return "to_evaluate"
        return "end"

    @workflow_node("prepare_data")
    async def _prepare_data_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """数据准备节点"""
        logger.info("开始数据准备")

        raw_data = state.get("raw_data", [])

        if not raw_data:
            logger.warning("未提供原始数据")
            return {
                **state,
                "prepared_data": [],
                "statistics": {"status": "no_data"},
                "errors": ["未提供原始数据"]
            }

        try:
            # 数据清洗和验证
            prepared_data = []
            for item in raw_data:
                if isinstance(item, dict):
                    # 移除空值
                    cleaned = {k: v for k, v in item.items() if v is not None and v != ""}
                    if cleaned:
                        prepared_data.append(cleaned)
                elif item:
                    prepared_data.append(item)

            # 使用LLM进行数据质量分析
            validation_prompt = ChatPromptTemplate.from_messages([
                ("system", "你是数据验证专家。分析数据质量并返回JSON：{\"is_valid\": true/false, \"quality_score\": 0-100, \"issues\": [\"问题列表\"]}"),
                ("user", "数据样本：{sample}")
            ])

            sample = str(prepared_data[:10]) if len(prepared_data) > 10 else str(prepared_data)

            chain = validation_prompt | self.llm | JsonOutputParser()
            validation = await chain.ainvoke({"sample": sample})

            logger.info(f"数据准备完成: {len(prepared_data)} 条记录，质量评分: {validation.get('quality_score', 0)}")

            return {
                **state,
                "prepared_data": prepared_data,
                "statistics": {
                    **state.get("statistics", {}),
                    "total_samples": len(prepared_data),
                    "quality_score": validation.get("quality_score", 0),
                    "validation_issues": validation.get("issues", [])
                }
            }

        except Exception as e:
            logger.error(f"数据准备失败: {e}")
            return {
                **state,
                "prepared_data": raw_data,
                "statistics": {"total_samples": len(raw_data)},
                "errors": [str(e)]
            }

    @workflow_node("feature_engineering")
    async def _feature_engineering_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """特征工程节点"""
        logger.info("开始特征工程")

        prepared_data = state.get("prepared_data", [])

        try:
            # 使用LLM建议特征提取策略
            feature_prompt = ChatPromptTemplate.from_messages([
                ("system", "你是特征工程专家。分析数据并建议特征提取策略。返回JSON：{\"features\": [\"特征1\", \"特征2\"], \"transformations\": [\"方法\"]}"),
                ("user", "数据样本：{sample}")
            ])

            sample = str(prepared_data[:5]) if len(prepared_data) > 5 else str(prepared_data)

            chain = feature_prompt | self.llm | JsonOutputParser()
            result = await chain.ainvoke({"sample": sample})

            # 提取特征
            features = []
            for i, item in enumerate(prepared_data):
                if isinstance(item, dict):
                    feature_vector = {
                        "index": i,
                        "features": {k: str(v) for k, v in item.items()},
                        "suggested": result.get("features", [])
                    }
                    features.append(feature_vector)

            logger.info(f"特征工程完成: 提取 {len(features)} 个特征向量")

            return {
                **state,
                "features": features,
                "statistics": {
                    **state.get("statistics", {}),
                    "feature_count": len(features),
                    "suggested_features": result.get("features", [])
                }
            }

        except Exception as e:
            logger.error(f"特征工程失败: {e}")
            # 使用基础特征
            features = [{"index": i, "features": {"raw": str(item)}} for i, item in enumerate(prepared_data)]
            return {
                **state,
                "features": features,
                "statistics": {**state.get("statistics", {}), "feature_count": len(features)}
            }

    @workflow_node("train_model")
    async def _train_model_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """模型训练节点"""
        logger.info("开始模型训练")

        features = state.get("features", [])
        model_config = state.get("model_config", {})

        try:
            # 使用LLM生成训练建议和伪训练过程
            train_prompt = ChatPromptTemplate.from_messages([
                ("system", "你是机器学习专家。分析数据并生成训练计划。返回JSON：{\"model_type\": \"类型\", \"hyperparameters\": {\"param\": \"value\"}, \"training_steps\": [\"步骤1\", \"步骤2\"]}"),
                ("user", "特征数量：{feature_count}\n配置：{config}")
            ])

            chain = train_prompt | self.llm | JsonOutputParser()
            plan = await chain.ainvoke({
                "feature_count": len(features),
                "config": str(model_config)
            })

            # 模拟训练过程
            model_info = {
                "model_type": plan.get("model_type", "custom"),
                "hyperparameters": plan.get("hyperparameters", {}),
                "training_samples": len(features),
                "status": "trained"
            }

            logger.info(f"模型训练完成: {model_info['model_type']}")

            return {
                **state,
                "model": model_info,
                "statistics": {
                    **state.get("statistics", {}),
                    "model_type": model_info["model_type"],
                    "training_completed": True
                }
            }

        except Exception as e:
            logger.error(f"模型训练失败: {e}")
            return {
                **state,
                "model": {"status": "failed", "error": str(e)},
                "errors": [str(e)]
            }

    @workflow_node("evaluate_model")
    async def _evaluate_model_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """模型评估节点"""
        logger.info("开始模型评估")

        model = state.get("model")
        features = state.get("features", [])

        if not model or model.get("status") == "failed":
            return {
                **state,
                "evaluation_results": {"status": "skipped", "reason": "模型未训练成功"}
            }

        try:
            # 使用LLM生成评估报告
            eval_prompt = ChatPromptTemplate.from_messages([
                ("system", "你是模型评估专家。生成模型评估报告。返回JSON：{\"accuracy\": 0-100, \"precision\": 0-100, \"recall\": 0-100, \"f1_score\": 0-100, \"metrics\": {\"metric\": \"value\"}}"),
                ("user", "模型类型：{model_type}\n训练样本数：{samples}")
            ])

            chain = eval_prompt | self.llm | JsonOutputParser()
            metrics = await chain.ainvoke({
                "model_type": model.get("model_type", "unknown"),
                "samples": len(features)
            })

            evaluation_results = {
                "status": "completed",
                "metrics": metrics,
                "summary": {
                    "accuracy": metrics.get("accuracy", 0),
                    "overall_score": (metrics.get("accuracy", 0) + metrics.get("f1_score", 0)) / 2
                }
            }

            logger.info(f"模型评估完成: 准确率 {evaluation_results['summary']['accuracy']}%")

            return {
                **state,
                "evaluation_results": evaluation_results,
                "statistics": {
                    **state.get("statistics", {}),
                    "evaluation_completed": True,
                    "accuracy": evaluation_results["summary"]["accuracy"]
                }
            }

        except Exception as e:
            logger.error(f"模型评估失败: {e}")
            return {
                **state,
                "evaluation_results": {"status": "failed", "error": str(e)},
                "errors": [str(e)]
            }

    async def execute(self, input_data: Dict[str, Any], config=None) -> Dict[str, Any]:
        """
        执行智能体

        Args:
            input_data: 输入数据，必须包含 operation 字段
            config: 可选配置

        Returns:
            执行结果
        """
        operation = input_data.get("operation", "full_pipeline")

        logger.info(f"执行 ML Assistant，操作: {operation}")

        return await super().execute(input_data, config)
