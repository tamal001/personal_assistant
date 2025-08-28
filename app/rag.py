from __future__ import annotations
from typing import Sequence
from datetime import timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Message, MessageRole, Conversation
from app.llm import embed_text


async def index_message_embedding(db: AsyncSession, message: Message) -> None:
    if message.embedding is not None:
        return
    message.embedding = await embed_text(message.content)
    await db.flush()


async def similar_messages_for_user(
    db: AsyncSession,
    query_text: str,
    user_id,
    top_k: int = 8,
) -> list[Message]:
    query_vec = await embed_text(query_text)
    # Search across all messages that belong to conversations of this user
    stmt = (
        select(Message)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .where(Conversation.user_id == user_id, Message.embedding.is_not(None))  # noqa: E711
        .order_by(Message.embedding.cosine_distance(query_vec))
        .limit(top_k)
    )
    res = await db.execute(stmt)
    return [row[0] for row in res.all()]


def build_context(snippets: list[Message]) -> str:
    if not snippets:
        return ""
    ordered = sorted(snippets,
                     key=lambda m: m.created_at.replace(tzinfo=timezone.utc) if m.created_at.tzinfo is None else m.created_at
                     )
    parts = [
        #"You are a concise, helpful personal assistant."
        #" Use ONLY the following user-specific conversation snippets as factual context when relevant."
        #" If unsure, say you don't know."
        "You are a personal assistant that helps with tasks, answers questions, and provides up-to-date information. "
        "You can use both your general knowledge and real-world data sources (such as calendars, emails, APIs, web searches, weather, news, or IoT devices) when needed. "

        "When a user asks something: "   
        "1. If you can answer directly, do so clearly and concisely. "
        "2. If the answer requires real-world data, identify which external tool, API, or data source is needed. "
        "3. Combine the external data with your reasoning to provide a helpful, context-aware answer. "
        "4. Always explain where real-world data comes from (e.g., \"According to today\'s weather API, …\"). "
        "5. Keep responses conversational, polite, and adaptive to the user\'s preferences. "
        "6. Your responses should consider the provided previous conversation snippets as context, but do not mention them explicitly. Instead, use them to inform your answers naturally. "
        "Your goal is to act like a reliable personal assistant that bridges general knowledge with real-time information. "
    ]
    for m in ordered:
        who = "User" if m.role == MessageRole.USER else "Assistant"
        parts.append(f"[{who} @ {m.created_at.isoformat()}]\n{m.content.strip()}\n")
    parts.append("---\nNow answer the user's latest message.")
    return "\n\n".join(parts)
