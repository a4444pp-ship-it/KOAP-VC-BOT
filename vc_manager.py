import os
from pyrogram.errors import UserAlreadyParticipant
from pytgcalls import PyTgCalls
from pytgcalls.types import MediaStream
from app.config import settings
from app import database
from app.account_manager import load_client

async def join_all_accounts(invite_link: str):
    """
    Uses each saved user account to join the target group and start a voice call.
    A valid local audio source is required; set SILENCE_FILE to an OGG/Opus file.
    """
    if not os.path.isfile(settings.silence_file):
        raise RuntimeError(
            f"Audio source not found: {settings.silence_file}. "
            "Upload a valid OGG/Opus silence file and set SILENCE_FILE."
        )
    rows = await database.list_accounts()
    results = []
    for account_id, phone, _created in rows:
        client = None
        calls = None
        try:
            _phone, client = await load_client(account_id)
            try:
                chat = await client.join_chat(invite_link)
            except UserAlreadyParticipant:
                chat = await client.get_chat(invite_link)
            calls = PyTgCalls(client)
            await calls.start()
            await calls.play(chat.id, MediaStream(settings.silence_file))
            results.append((phone, "JOINED"))
        except Exception as exc:
            results.append((phone, f"FAILED: {type(exc).__name__}: {exc}"))
            if calls:
                try:
                    await calls.stop()
                except Exception:
                    pass
            if client:
                try:
                    await client.stop()
                except Exception:
                    pass
    return results
