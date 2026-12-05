# Generate locally. Never commit or share the printed session string.
import asyncio, os
from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.sessions import StringSession
load_dotenv()

async def main():
    async with TelegramClient(StringSession(), int(os.environ["API_ID"]), os.environ["API_HASH"]) as client:
        print("\nCopy this USER_SESSION into Render secrets. Keep it private:\n")
        print(client.session.save())

if __name__ == "__main__":
    asyncio.run(main())
