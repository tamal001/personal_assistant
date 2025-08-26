from __future__ import annotations
import asyncio
import google.generativeai as genai
from app.config import settings

# Configure Gemini client
if settings.google_api_key:
    genai.configure(api_key=settings.google_api_key)

# Model ids; update if Google changes names
CHAT_MODEL = "gemini-1.5-pro"
EMBED_MODEL = "text-embedding-004"  # 768-dim


async def embed_text(text: str) -> list[float]:
    loop = asyncio.get_running_loop()

    def _embed_blocking() -> list[float]:
        emb = genai.embed_content(model=EMBED_MODEL, content=text)
        return emb["embedding"] if isinstance(emb, dict) else emb.embedding

    return await loop.run_in_executor(None, _embed_blocking)


async def generate_reply(prompt: str, system_instruction: str | None = None) -> str:
    loop = asyncio.get_running_loop()

    def _gen_blocking() -> str:
        model = genai.GenerativeModel(model_name=CHAT_MODEL, system_instruction=system_instruction)
        resp = model.generate_content(prompt)
        return resp.text

    return await loop.run_in_executor(None, _gen_blocking)
