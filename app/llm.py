from __future__ import annotations
import asyncio
import google.generativeai as genai
from app.config import settings
import time

# Configure Gemini client
if settings.google_api_key:
    genai.configure(api_key=settings.google_api_key)

# Model ids; update if Google changes names
CHAT_MODEL = "gemini-2.5-flash"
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
        model = genai.GenerativeModel(model_name=CHAT_MODEL, system_instruction=system_instruction,)
        #message = []
        for attempt in range(3):
            try:
                #message = [{"role": "user", "parts": [prompt]}]
                #print("Givent prompt to Gemini:", prompt)
                #print("")
                resp = model.generate_content(contents=prompt)
                return resp.text
            except Exception as e:
                print(f"Retry {attempt+1}: error: {e}")
                time.sleep(2)
        raise RuntimeError("Failed to generate reply from Gemini after 3 attempts")

    return await loop.run_in_executor(None, _gen_blocking)
