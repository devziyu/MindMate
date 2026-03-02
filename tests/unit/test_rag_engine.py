import pytest
import asyncio
from services.rag import RAGEngine, RetrievalStrategy, ConversationHistory

@pytest.mark.asyncio
async def test_conversation_history():
    history = ConversationHistory(max_history=5)
    history.add_message("user", "Hello")
    history.add_message("assistant", "Hi there")
    
    messages = history.get_history()
    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    
    context = history.get_context_string()
    assert "Hello" in context
    assert "Hi there" in context
