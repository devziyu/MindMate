import pytest
import asyncio
from services.upload import DocumentType, TextChunker, UploadManager

@pytest.mark.asyncio
async def test_text_chunker():
    chunker = TextChunker(chunk_size=100, chunk_overlap=20)
    text = "a" * 300  # 300 characters
    chunks = await chunker.chunk(text)
    
    assert len(chunks) > 1
    assert chunks[0]["chunk_index"] == 0
    assert chunks[0]["chunk_size"] <= 100
