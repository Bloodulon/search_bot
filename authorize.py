from __future__ import annotations

import argparse
import asyncio

from telethon import TelegramClient

from app.config import load_settings


async def authorize(check_only: bool) -> int:
    settings = load_settings()
    client = TelegramClient(settings.session, settings.api_id, settings.api_hash)

    try:
        await client.connect()
        if await client.is_user_authorized():
            me = await client.get_me()
            identity = getattr(me, "username", None) or getattr(me, "id", "unknown")
            print(f"Telegram session is authorized: {identity}")
            return 0

        if check_only:
            print("Telegram session is not authorized.")
            return 1

        await client.start(phone=settings.phone)
        me = await client.get_me()
        identity = getattr(me, "username", None) or getattr(me, "id", "unknown")
        print(f"Telegram authorization completed: {identity}")
        return 0
    finally:
        await client.disconnect()


def main() -> None:
    parser = argparse.ArgumentParser(description="Authorize the Telegram user session.")
    parser.add_argument("--check", action="store_true", help="Only verify the existing session.")
    args = parser.parse_args()
    raise SystemExit(asyncio.run(authorize(args.check)))


if __name__ == "__main__":
    main()
