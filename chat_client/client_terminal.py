# client.py
import asyncio
import uuid
from app.schemas import ChatRequest, SearchRequest
from app.models import User
from app.db import get_db
from app.main import chat, get_conversation, search
from sqlalchemy import text

# Create a fake current user for testing
async def get_test_user(db):
    # Replace with actual lookup if needed
    res = await db.execute(text("SELECT id FROM users LIMIT 1;"))
    row = res.first()
    if row:
        user = await db.get(User, row[0])
    else:
        user = User(name="Test User", api_key_hash="dummy")
        db.add(user)
        await db.commit()
        await db.refresh(user)
    return user


async def run_client():
    async for db in get_db():
        user = await get_test_user(db)

        while True:
            cmd = input("\nEnter command (chat/search/history/quit): ").strip().lower()

            if cmd == "quit":
                break

            elif cmd == "chat":
                message = input("You: ")
                req = ChatRequest(message=message, conversation_id=None)
                resp = await chat(req, db=db, user=user)
                print(f"Assistant: {resp.reply}")

            elif cmd == "search":
                query = input("Search query: ")
                req = SearchRequest(query=query, top_k=3)
                resp = await search(req, db=db, user=user)
                print("Search Results:")
                for r in resp["results"]:
                    print(f"- ({r['role']}) {r['content']}")

            elif cmd == "history":
                convo_id = input("Conversation ID: ")
                try:
                    convo = await get_conversation(uuid.UUID(convo_id), db=db, user=user)
                    for m in convo.messages:
                        print(f"[{m.role}] {m.content}")
                except Exception as e:
                    print("Error:", e)

            else:
                print("Unknown command.")


if __name__ == "__main__":
    asyncio.run(run_client())
