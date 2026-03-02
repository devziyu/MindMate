from typing import Any, Dict, List, Optional, Tuple
from abc import ABC, abstractmethod
import logging
import os

logger = logging.getLogger(__name__)

class VectorStoreAdapter(ABC):
    """Abstract base class for vector store adapters."""

    @abstractmethod
    async def add_vectors(self, vectors: List[List[float]], documents: List[str], metadatas: List[Dict]) -> List[str]:
        """Add vectors to the store."""
        pass

    @abstractmethod
    async def search(self, query_vector: List[float], top_k: int = 10, filter_dict: Optional[Dict] = None) -> List[Dict]:
        """Search for similar vectors."""
        pass

    @abstractmethod
    async def delete(self, ids: List[str]) -> bool:
        """Delete vectors by IDs."""
        pass

    @abstractmethod
    async def update(self, id: str, vector: Optional[List[float]] = None, metadata: Optional[Dict] = None) -> bool:
        """Update a vector."""
        pass

    @abstractmethod
    async def count(self) -> int:
        """Count total vectors."""
        pass


class ChromaStoreAdapter(VectorStoreAdapter):
    """ChromaDB implementation of vector store."""

    def __init__(self, collection_name: str = "mindmate", persist_directory: str = "./data/chroma"):
        self.collection_name = collection_name
        self.persist_directory = persist_directory
        self._client = None
        self._collection = None
        self._initialized = False

    async def initialize(self):
        """Initialize the ChromaDB client."""
        if self._initialized:
            return
        
        import chromadb
        from chromadb.config import Settings
        
        os.makedirs(self.persist_directory, exist_ok=True)
        self._client = chromadb.PersistentClient(path=self.persist_directory)
        self._collection = self._client.get_or_create_collection(self.collection_name)
        self._initialized = True
        logger.info(f"ChromaDB initialized: {self.collection_name}")

    async def add_vectors(self, vectors: List[List[float]], documents: List[str], metadatas: List[Dict]) -> List[str]:
        await self.initialize()
        import uuid
        
        ids = [str(uuid.uuid4()) for _ in documents]
        self._collection.add(
            ids=ids,
            embeddings=vectors,
            documents=documents,
            metadatas=metadatas
        )
        return ids

    async def search(self, query_vector: List[float], top_k: int = 10, filter_dict: Optional[Dict] = None) -> List[Dict]:
        await self.initialize()
        
        results = self._collection.query(
            query_embeddings=[query_vector],
            n_results=top_k,
            where=filter_dict
        )
        
        return [
            {
                "id": results["ids"][0][i],
                "document": results["documents"][0][i],
                "metadata": results["metadatas"][0][i],
                "score": results["distances"][0][i] if "distances" in results else 0.0
            }
            for i in range(len(results["ids"][0]))
        ]

    async def delete(self, ids: List[str]) -> bool:
        await self.initialize()
        self._collection.delete(ids=ids)
        return True

    async def update(self, id: str, vector: Optional[List[float]] = None, metadata: Optional[Dict] = None) -> bool:
        await self.initialize()
        if metadata:
            self._collection.update(ids=[id], metadatas=[metadata])
        if vector:
            self._collection.update(ids=[id], embeddings=[vector])
        return True

    async def count(self) -> int:
        await self.initialize()
        return self._collection.count()
