import pytest
import asyncio
from services.vector_store import ChromaStoreAdapter

@pytest.mark.asyncio
async def test_chroma_adapter():
    adapter = ChromaStoreAdapter(collection_name="test_collection")
    await adapter.initialize()
    
    # Test adding vectors
    ids = await adapter.add_vectors(
        vectors=[[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]],
        documents=["test doc 1", "test doc 2"],
        metadatas=[{"id": 1}, {"id": 2}]
    )
    assert len(ids) == 2
    
    # Test count
    count = await adapter.count()
    assert count >= 2
