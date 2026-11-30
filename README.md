# KOAP VC Manager — Deploy-ready safe starter

An owner-only Telegram bot for maintaining an account-label registry and tracking group-link requests.

## Features
- Owner-only access check
- Inline control panel
- Account label registry: add, list, remove
- Group-link request inbox: receive, list, close
- Dashboard counters
- SQLite database with persistent storage path
- Audit log
- Procfile and Dockerfile

## Important scope
This project deliberately does **not** collect Telegram phone numbers, login codes, 2FA passwords, or session strings. It does not automate multiple accounts joining a group or voice chat. It records group links for owner review and manages labels/status records only.

## Deploy to Aoi Hosting
1. Create a GitHub repository named `KOAP-VC-Manager`.
2. Upload all files from this folder.
3. In Aoi Hosting, connect the GitHub repository.
4. Select a Python worker / background process (not a static website).
5. Set the start command to `python bot.py` (or use the included `Procfile`).
6. Add Environment Variables:
   - `BOT_TOKEN` — token from `@BotFather`
   - `OWNER_ID` — your numeric Telegram user ID
   - `DB_PATH` — for example `data/koap_vc_manager.sqlite3`
7. Attach persistent storage if Aoi provides it. Point `DB_PATH` inside that mounted persistent directory.
8. Deploy and inspect logs. You should see `KOAP VC Manager is starting`.

## Commands
- `/start`
- `/help`
- `/addaccount MyAccount-01`
- `/accounts`
- `/removeaccount 1`
- `/requests`
- `/close 1`
- `/stats`
- `/cancel`

Send a Telegram `t.me` group link to the bot to save it as a pending request.

## Security
- Never commit `.env`, tokens, login codes, 2FA passwords, or Telegram session strings.
- Set a strong unique bot token and rotate it with BotFather if exposed.
- Restrict hosting dashboard access.
- Back up the persistent database securely.
- Do not use a temporary/ephemeral filesystem for the database if you need data to survive restarts.
