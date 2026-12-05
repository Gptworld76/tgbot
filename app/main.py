import asyncio
import logging
from .config import load_config
from .storage import Store
from .business_mode import run_business
from .userbot_mode import run_userbot
from .miniapp import create_app
import uvicorn
import os

logging.basicConfig(level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")

async def main():
    cfg = load_config()
    store = Store(cfg.data_dir)
    await store.init()
    jobs = []
    if cfg.run_mode in {"business", "both"}:
        jobs.append(asyncio.create_task(run_business(cfg, store)))
    if cfg.run_mode in {"userbot", "both"}:
        jobs.append(asyncio.create_task(run_userbot(cfg, store)))
    if cfg.mini_app_url:
        app = create_app(cfg, store)
        server = uvicorn.Server(uvicorn.Config(app, host="0.0.0.0", port=int(os.getenv("PORT", "10000")), log_level="info"))
        jobs.append(asyncio.create_task(server.serve()))
    if not jobs:
        raise RuntimeError("No services enabled. Configure RUN_MODE and/or MINI_APP_URL.")
    await asyncio.gather(*jobs)

if __name__ == "__main__":
    asyncio.run(main())
