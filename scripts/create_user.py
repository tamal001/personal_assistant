import asyncio
import argparse
import secrets
import hashlib
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy import select
from app.config import settings
from app.db import Base
from app.models import User


def hash_api_key(api_key: str) -> str:
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()


async def main(name: str | None, external_id: str | None):
    engine = create_async_engine(settings.database_url, echo=False, future=True)
    async_session = async_sessionmaker(engine, expire_on_commit=False)

    async with engine.begin() as conn:
        # Ensure tables exist
        await conn.run_sync(Base.metadata.create_all)
        await conn.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS vector;")

    api_key = secrets.token_urlsafe(32)
    api_key_hash = hash_api_key(api_key)

    async with async_session() as session:
        user = User(name=name, external_id=external_id, api_key_hash=api_key_hash)
        session.add(user)
        await session.commit()
        print("User created.")
        print("User ID:", user.id)
        print("API Key (store this securely!):", api_key)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create a user and API key")
    parser.add_argument("--name", type=str, default=None)
    parser.add_argument("--external-id", type=str, default=None)
    args = parser.parse_args()
    asyncio.run(main(args.name, args.external_id))
