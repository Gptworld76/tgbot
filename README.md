# SHERLOK GRAM — Render/GitHub

Python Telegram Business + Userbot project. This is a functional starter build; test with a secondary account before enabling it on a primary account.

## Features
- `.mute` in a private chat enables local auto-delete of future incoming messages from that chat. A confirmation message is sent into that chat, showing the chat name and local timestamp.
- `.muteoff` disables it and sends a confirmation.
- Messages are stored in SQLite before deletion, so the owner can inspect text in `/panel` → Archive.
- `.obxodmute` explains local handling; it does not bypass Telegram restrictions, blocks, or another user's moderation.
- `.calc`, `.rev`, `.mock`, `.af`, `.note`, `.notes`, `.archive`, `.ai`, `.search`, `.tr` are owner-only private-chat utilities.
- `/panel` — inline control panel with stats, muted chats, archive, notes, AI help and settings.
- `/note text` — save a note; `/note` lists notes.
- Userbot utilities: `.calc`, `.rev`, `.mock`, `.af`, `.notes`, `.archive`, `.ai`, `.search`, `.tr` (reply to a voice/audio message).
- `/ai question` — optional AI via `OPENAI_API_KEY`.
- `/search query` — Wikipedia search.
- `/autoreply_on`, `/autoreply_off`, `/autoreply_text text` — Business auto-reply settings.
- Business messages are archived; muted chats are deleted only if the connected Business account grants the necessary Telegram rights.
- Edited incoming messages are saved as archive entries in Userbot mode.

## Local setup
1. Python 3.11+.
2. Copy `.env.example` to `.env`.
3. Fill `OWNER_ID` with your numeric Telegram user ID.
4. For Business: create a bot with @BotFather, enable Business Mode if available, set `BOT_TOKEN`, connect it in Telegram Business settings, and grant only the rights needed.
5. For Userbot: get `API_ID` and `API_HASH` from https://my.telegram.org, then run `python generate_session.py` locally and put the printed string into `USER_SESSION`. Never upload it to GitHub.
6. Install and run:
   ```bash
   pip install -r requirements.txt
   python -m app.main
   ```

## Render
- Push this directory to a **private** GitHub repository.
- Create a Render Background Worker from the repo; `render.yaml` is included.
- Add secrets in Render Environment: `BOT_TOKEN`, `OWNER_ID`, `API_ID`, `API_HASH`, `USER_SESSION`, optional `OPENAI_API_KEY`.
- `RUN_MODE=both` starts both connections. Use `business` or `userbot` if only one is configured.
- The blueprint mounts `/var/data`. Persistent disks require a paid Render service. Without persistent storage, local SQLite and session state can be lost after redeploy.
- Run only one instance for a given Userbot session.

## Notes and limitations
- The Telegram Business Bot API receives only updates and actions permitted by the account's granted business rights.
- Userbot actions run as the account that authorized the Telethon session. Use this only on your own account and conversations.
- `.spam` mass messaging and moderation evasion are intentionally not implemented. No command bypasses Telegram blocks, mutes, or rate limits.
- Telegram may restrict deletion based on chat type, account permissions, message age, and API method availability. Check Render logs if deletion fails.
- This project does not guarantee uninterrupted uptime; Render service plan and Telegram connectivity apply.
