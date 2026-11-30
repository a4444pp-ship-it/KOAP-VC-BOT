# KOAP VC Manager v2

A Python Telegram control bot for one owner and up to 10 Telegram user accounts.

## Features
- Owner-only bot commands
- User-account login with phone number, Telegram code and optional 2FA
- Encrypted Pyrogram session strings stored in SQLite
- Account listing and removal
- `/joinall LINK` attempts to join each saved account to a group and start its voice chat stream
- Environment-based configuration for hosting

## Hosting environment variables
Set these in your Aoi Hosting service settings (do not put secrets in source code):

- `BOT_TOKEN`: BotFather token
- `OWNER_ID`: your numeric Telegram user ID
- `API_ID` and `API_HASH`: from https://my.telegram.org
- `SESSION_ENCRYPTION_KEY`: generate once with:
  `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
- `DB_PATH`: persistent path, default `data/koap.sqlite3`
- `MAX_ACCOUNTS`: default 10
- `SILENCE_FILE`: path to a valid OGG/Opus audio source

## Run
```bash
pip install -r requirements.txt
python bot.py
```

## Commands
- `/start`
- `/addaccount`
- `/accounts`
- `/remove ID`
- `/joinall https://t.me/group_or_invite`
- `/cancel`

## Important deployment notes
1. Attach a **persistent disk/volume** and set `DB_PATH` inside it. Ephemeral filesystems can erase sessions on redeploy/restart.
2. Keep `SESSION_ENCRYPTION_KEY` unchanged. If it changes, previously saved sessions cannot be decrypted.
3. Never share the bot token, API hash, OTP, 2FA password, database, or session strings.
4. Voice-chat streaming requires a valid OGG/Opus file at `SILENCE_FILE` and FFmpeg/compatible system libraries. Test with one account and a private test group before adding all accounts.
5. Telegram may limit or restrict account actions. Use only accounts you own or are authorized to operate and follow Telegram's terms.
6. This package is a deployable baseline, not a guarantee that every Aoi Hosting plan supports PyTgCalls native dependencies. Confirm the plan supports persistent storage, long-running workers, and FFmpeg.

## Security
- Only the configured `OWNER_ID` can use commands.
- Session strings are encrypted at rest with Fernet.
- OTP and 2FA passwords are not written to the database or application logs.
- Remove an account from the database with `/remove ID`; also revoke its active Telegram sessions from Telegram Settings if you suspect exposure.
