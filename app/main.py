from __future__ import annotations
import uuid
from fastapi import FastAPI, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.db import Base, engine, get_db
from app.config import settings
from app.models import User, Conversation, Message, MessageRole
from app.schemas import ChatRequest, ChatResponse, ConversationRead, SearchRequest, MessageRead
from app.rag import index_message_embedding, similar_messages_for_user, build_context
from app.llm import generate_reply, embed_text
from app.auth import get_current_user

app = FastAPI(title=settings.app_name)


@app.on_event("startup")
async def on_startup():
    # Ensure pgvector extension & tables exist
    async with engine.begin() as conn:
        await conn.execute(func.now())  # "touch" connection
        await conn.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS vector;")
        
        # Drop old index if exists
        await conn.exec_driver_sql("DROP INDEX IF EXISTS ix_messages_embedding;")
        # Create IVFFlat index (tune lists=100 based on data size)
        await conn.exec_driver_sql("""
            CREATE INDEX IF NOT EXISTS messages_embedding_ivfflat
            ON messages
            USING ivfflat (embedding vector_cosine_ops)
            WITH (lists = 100);
        """)

        await conn.run_sync(Base.metadata.create_all)


@app.get("/health")
async def health():
    return {"status": "ok"}

@app.middleware("http")
async def log_requests(request: Request, call_next):
    body = await request.body()
    print("➡️ NEW REQUEST")
    print("Path:", request.url.path)
    print("Headers:", dict(request.headers))
    print("Query params:", dict(request.query_params))
    print("Body:", body.decode() if body else None)
    response = await call_next(request)
    return response

@app.post("/chat", response_model=ChatResponse)
async def chat(
    req: ChatRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    print(req.message)
    if not req.message or not req.message.strip():
        raise HTTPException(400, "Message cannot be empty")

    # Get or create conversation owned by this user
    convo: Conversation | None = None
    if req.conversation_id:
        res = await db.execute(
            select(Conversation).where(Conversation.id == req.conversation_id, Conversation.user_id == user.id)
        )
        convo = res.scalars().first()
        if not convo:
            raise HTTPException(404, "Conversation not found")
    else:
        convo = Conversation(user_id=user.id, title=(req.message[:60] + ("…" if len(req.message) > 60 else "")))
        db.add(convo)
        await db.flush()

    # Store user message
    user_msg = Message(conversation_id=convo.id, role=MessageRole.USER, content=req.message)
    db.add(user_msg)
    await db.flush()

    # Embed the user message
    await index_message_embedding(db, user_msg)

    # Build RAG context from similar messages across ALL conversations of this user
    top_k = req.top_k or settings.retrieval_top_k
    neighbors = await similar_messages_for_user(db, req.message, user_id=user.id, top_k=top_k)

    context = build_context(neighbors)

    system_instruction = (
        "You are a text-only personal assistant. Be brief but helpful. "
        "Cite from provided snippets implicitly; don't fabricate details."
    )
    prompt = f"{context}\n\nUser: {req.message}\nAssistant:"
    reply = await generate_reply(prompt, system_instruction=system_instruction)

    # Store assistant reply and embed it as well
    asst_msg = Message(conversation_id=convo.id, role=MessageRole.ASSISTANT, content=reply)
    db.add(asst_msg)
    await db.flush()
    try:
        asst_msg.embedding = await embed_text(asst_msg.content)
    except Exception:
        pass

    await db.commit()

    return ChatResponse(
        conversation_id=convo.id,
        reply=reply,
        retrieved_context=[m.content for m in neighbors],
    )


@app.get("/conversations/{conversation_id}", response_model=ConversationRead)
async def get_conversation(
    conversation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    res = await db.execute(select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == user.id))
    convo = res.scalars().first()
    if not convo:
        raise HTTPException(404, "Conversation not found")

    res = await db.execute(select(Message).where(Message.conversation_id == conversation_id).order_by(Message.created_at.asc()))
    messages = [MessageRead.model_validate(m) for m in res.scalars().all()]
    return ConversationRead(id=convo.id, title=convo.title, messages=messages)


@app.post("/search")
async def search(
    req: SearchRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query_vec = await embed_text(req.query)
    stmt = (
        select(Message)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .where(Conversation.user_id == user.id, Message.embedding != None)  # noqa: E711
        .order_by((Message.embedding).l2_distance(query_vec))  # alternative: cosine_distance
        .limit(req.top_k)
    )
    res = await db.execute(stmt)
    matches = res.scalars().all()
    return {
        "results": [
            {
                "message_id": str(m.id),
                "conversation_id": str(m.conversation_id),
                "role": m.role,
                "content": m.content,
                "created_at": m.created_at.isoformat(),
            }
            for m in matches
        ]
    }
