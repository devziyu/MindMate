from typing import Any, Dict, List, Optional, TypedDict
import logging
from langgraph.graph import StateGraph, END

from agents.core import BaseAgent, AgentType, workflow_node, conditional_edge
from services.rag.engine import RAGEngine

logger = logging.getLogger(__name__)

class KnowledgeChatState(TypedDict):
    query: str
    context: Optional[str]
    response: Optional[str]
    sources: List[Dict]
    error: Optional[str]
    iterations: int

class KnowledgeChatAgent(BaseAgent):
    """Knowledge base chat agent using RAG."""

    def __init__(
        self,
        agent_id: str = "knowledge_chat",
        rag_engine: Optional[RAGEngine] = None,
        system_prompt: Optional[str] = None
    ):
        super().__init__(
            agent_id=agent_id,
            name="Knowledge Chat Agent",
            description="Chat with your knowledge base using RAG",
            agent_type=AgentType.KNOWLEDGE_CHAT
        )
        self.rag_engine = rag_engine
        self.system_prompt = system_prompt or self._default_prompt()

    def _default_prompt(self) -> str:
        return """You are a helpful assistant that answers questions based on the provided context.
        If the answer is not in the context, say so. Always cite your sources."""

    def build_graph(self) -> StateGraph:
        """Build the LangGraph workflow."""
        graph = StateGraph(KnowledgeChatState)

        # Add nodes
        graph.add_node("retrieve", self._retrieve_node)
        graph.add_node("generate", self._generate_node)
        graph.add_node("error_handler", self._error_handler_node)

        # Add edges
        graph.set_entry_point("retrieve")
        graph.add_edge("retrieve", "generate")
        graph.add_conditional_edges(
            "generate",
            self._check_error,
            {
                "error": "error_handler",
                "end": END
            }
        )
        graph.add_edge("error_handler", END)

        return graph.compile()

    def get_initial_state(self) -> Dict[str, Any]:
        return {
            "query": "",
            "context": None,
            "response": None,
            "sources": [],
            "error": None,
            "iterations": 0
        }

    @workflow_node("retrieve")
    async def _retrieve_node(self, state: KnowledgeChatState) -> KnowledgeChatState:
        """Retrieve relevant documents."""
        try:
            if not self.rag_engine:
                raise ValueError("RAG engine not initialized")

            results = await self.rag_engine.retrieve(
                state["query"],
                top_k=5
            )

            sources = [
                {
                    "content": r.content,
                    "metadata": r.metadata,
                    "score": r.score
                }
                for r in results
            ]

            state["sources"] = sources
            state["iterations"] += 1
            logger.info(f"Retrieved {len(sources)} documents")

            return state

        except Exception as e:
            logger.error(f"Error in retrieve: {e}")
            state["error"] = str(e)
            return state

    @workflow_node("generate")
    async def _generate_node(self, state: KnowledgeChatState) -> KnowledgeChatState:
        """Generate response."""
        try:
            context = "

".join([s["content"] for s in state["sources"]])

            result = await self.rag_engine.query(
                question=state["query"],
                system_prompt=self.system_prompt
            )

            state["response"] = result["response"]
            state["context"] = context
            logger.info("Response generated successfully")

            return state

        except Exception as e:
            logger.error(f"Error in generate: {e}")
            state["error"] = str(e)
            return state

    @workflow_node("error_handler")
    async def _error_handler_node(self, state: KnowledgeChatState) -> KnowledgeChatState:
        """Handle errors."""
        error_msg = state.get("error", "Unknown error")
        state["response"] = f"An error occurred: {error_msg}"
        state["error"] = None
        return state

    def _check_error(self, state: KnowledgeChatState) -> str:
        """Check if there's an error."""
        return "error" if state.get("error") else "end"
