from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)

class RetrievalStrategy(Enum):
    SEMANTIC = "semantic"
    KEYWORD = "keyword"
    HYBRID = "hybrid"

@dataclass
class RetrievalResult:
    content: str
    score: float
    metadata: Dict
    source: str = "vector_store"

class QueryRewriter:
    def __init__(self, llm):
        self.llm = llm

    async def rewrite(self, query: str, context: Optional[str] = None) -> str:
        return query

    async def expand(self, query: str, num_expansions: int = 3) -> List[str]:
        return [query, query.lower(), query.replace("?", "")]

class Reranker:
    async def rerank(self, query: str, results: List[RetrievalResult], top_k: int = 10) -> List[RetrievalResult]:
        return sorted(results, key=lambda x: x.score, reverse=True)[:top_k]

class ContextCompressor:
    def __init__(self, max_tokens: int = 4000):
        self.max_tokens = max_tokens

    async def compress(self, results: List[RetrievalResult], query: str) -> str:
        contexts = []
        total_chars = 0
        max_chars = self.max_tokens * 4

        for result in results:
            if total_chars + len(result.content) > max_chars:
                break
            contexts.append(result.content)
            total_chars += len(result.content)

        return "\n\n".join(contexts)

class ConversationHistory:
    def __init__(self, max_history: int = 10):
        self.max_history = max_history
        self._history: List[Dict] = []

    def add_message(self, role: str, content: str) -> None:
        self._history.append({"role": role, "content": content})
        if len(self._history) > self.max_history * 2:
            self._history = self._history[-self.max_history * 2:]

    def get_history(self) -> List[Dict]:
        return self._history.copy()

    def clear(self) -> None:
        self._history.clear()

    def get_context_string(self) -> str:
        lines = []
        for msg in self._history:
            role = msg["role"]
            content = msg["content"]
            lines.append(f"{role}: {content}")
        return "\n".join(lines)

class RAGEngine:
    def __init__(self, vector_store, embedding_service, llm, retrieval_strategy: RetrievalStrategy = RetrievalStrategy.SEMANTIC):
        self.vector_store = vector_store
        self.embedding_service = embedding_service
        self.llm = llm
        self.retrieval_strategy = retrieval_strategy
        self.query_rewriter = QueryRewriter(llm)
        self.reranker = Reranker()
        self.compressor = ContextCompressor()
        self.conversation = ConversationHistory()

    async def retrieve(self, query: str, top_k: int = 10, filter_dict: Optional[Dict] = None) -> List[RetrievalResult]:
        rewritten_query = await self.query_rewriter.rewrite(query)
        query_embedding = await self.embedding_service.embed_query(rewritten_query)
        results = await self.vector_store.search(query_vector=query_embedding, top_k=top_k, filter_dict=filter_dict)

        retrieval_results = [
            RetrievalResult(
                content=r["document"],
                score=1.0 - r.get("score", 0),
                metadata=r.get("metadata", {})
            )
            for r in results
        ]

        reranked = await self.reranker.rerank(query, retrieval_results, top_k)
        return reranked

    async def generate(self, query: str, context: str, system_prompt: Optional[str] = None) -> str:
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        for msg in self.conversation.get_history():
            messages.append(msg)

        user_message = "Context:\n" + context + "\n\nQuestion: " + query
        messages.append({"role": "user", "content": user_message})

        response = await self.llm.ainvoke(messages)
        return response.content if hasattr(response, "content") else str(response)

    async def query(self, question: str, top_k: int = 5, system_prompt: Optional[str] = None) -> Dict[str, Any]:
        self.conversation.add_message("user", question)
        results = await self.retrieve(question, top_k=top_k)
        context = await self.compressor.compress(results, question)
        response = await self.generate(question, context, system_prompt)
        self.conversation.add_message("assistant", response)

        return {
            "response": response,
            "sources": [{"content": r.content, "metadata": r.metadata, "score": r.score} for r in results]
        }

    def clear_conversation(self) -> None:
        self.conversation.clear()
