from typing import List, Optional
import logging
from langchain_openai import OpenAIEmbeddings
from langchain_ollama import OllamaEmbeddings

logger = logging.getLogger(__name__)

class EmbeddingService:
    def __init__(self, backend: str = "openai", model: Optional[str] = None):
        self.backend = backend
        self._embeddings = None
        self._model = model
        
    async def initialize(self):
        if self._embeddings is not None:
            return
        if self.backend == "openai" or self.backend == "siliconflow":
            model = self._model or "text-embedding-3-small"
            self._embeddings = OpenAIEmbeddings(model=model)
        elif self.backend == "ollama":
            model = self._model or "nomic-embed-text"
            self._embeddings = OllamaEmbeddings(model=model)
        else:
            raise ValueError(f"Unknown embedding backend: {self.backend}")
        logger.info(f"Embedding service initialized: {self.backend}/{self._embeddings.model}")

    async def embed_text(self, text: str) -> List[float]:
        await self.initialize()
        return await self._embeddings.aembed_query(text)

    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        await self.initialize()
        return await self._embeddings.aembed_documents(texts)

    async def embed_query(self, query: str) -> List[float]:
        return await self.embed_text(query)

_embedding_service: Optional[EmbeddingService] = None

def get_embedding_service() -> EmbeddingService:
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
