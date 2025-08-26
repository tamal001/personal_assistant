from __future__ import annotations
import uuid
from pydantic import BaseModel, Field
from typing import List, Optional


class ChatRequest(BaseModel):
    conversation_id: Optional[uuid.UUID] = None
    message: str
    top_k: Optional[int] = None


class ChatResponse(BaseModel):
    conversation_id: uuid.UUID
    reply: str
    retrieved_context: List[str]


class SearchRequest(BaseModel):
    query: str
    top_k: int = 5


class MessageRead(BaseModel):
    id: uuid.UUID
    role: str
    content: str

    class Config:
        from_attributes = True


class ConversationRead(BaseModel):
    id: uuid.UUID
    title: Optional[str]
    messages: List[MessageRead] = []

    class Config:
        from_attributes = True
