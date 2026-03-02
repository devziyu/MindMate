from typing import Any, Dict, List, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)

class IndexDocumentRequest(BaseModel):
    document_id: str
    content: str
    metadata: Optional[Dict] = None

class SearchRequest(BaseModel):
    query: str
    top_k: int = 10
    filter: Optional[Dict] = None

class KnowledgeMCPServer:
    def __init__(self, vector_store, embedding_service):
        self.vector_store = vector_store
        self.embedding_service = embedding_service
        self.app = FastAPI(title="Knowledge MCP Server")
        self._setup_routes()

    def _setup_routes(self):
        @self.app.post("/tools/index_document")
        async def index_document(req: IndexDocumentRequest):
            try:
                embedding = await self.embedding_service.embed_text(req.content)
                doc_id = await self.vector_store.add_vectors(
                    vectors=[embedding],
                    documents=[req.content],
                    metadatas=[req.metadata or {}]
                )
                return {"success": True, "document_id": doc_id[0]}
            except Exception as e:
                logger.error(f"Error indexing document: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/tools/search")
        async def search(req: SearchRequest):
            try:
                query_embedding = await self.embedding_service.embed_query(req.query)
                results = await self.vector_store.search(
                    query_vector=query_embedding,
                    top_k=req.top_k,
                    filter_dict=req.filter
                )
                return {"success": True, "results": results}
            except Exception as e:
                logger.error(f"Error searching: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.get("/health")
        async def health():
            return {"status": "healthy"}
