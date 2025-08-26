from __future__ import annotations
import hashlib
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db import get_db
from app.models import User


def hash_api_key(api_key: str) -> str:
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()


async def get_current_user(
    db: AsyncSession = Depends(get_db),
    x_api_key: str | None = Header(None, alias="x-api-key"),
) -> User:
    print("🔎 In get_current_user")
    print("X-API-Key:", x_api_key)

    if not x_api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing X-API-Key header")
    key_hash = hash_api_key(x_api_key)
    res = await db.execute(select(User).where(User.api_key_hash == key_hash))
    user = res.scalars().first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")
    return user
