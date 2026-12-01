from __future__ import annotations

import argparse
import asyncio
import getpass
import sys

import qrcode
from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError

from app.config import load_settings


def print_qr(url: str) -> None:
    qr = qrcode.QRCode(border=2)
    qr.add_data(url)
    qr.make(fit=True)
    try:
        qr.print_ascii(tty=sys.stdout.isatty(), invert=True)
    except UnicodeEncodeError:
        print("Terminal encoding cannot display the QR code.")
        print(f"Open this Telegram login link on another device: {url}")


async def authorize(check_only: bool, qr_login: bool) -> int:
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

        if qr_login:
            login = await client.qr_login()
            print("Open Telegram: Settings -> Devices -> Link Desktop Device")
            print_qr(login.url)
            try:
                await login.wait()
            except SessionPasswordNeededError:
                password = getpass.getpass("Telegram 2FA password: ")
                await client.sign_in(password=password)
        else:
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
    parser.add_argument("--qr", action="store_true", help="Authorize by scanning a QR code.")
    args = parser.parse_args()
    raise SystemExit(asyncio.run(authorize(args.check, args.qr)))


if __name__ == "__main__":
    main()
