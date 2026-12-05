import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class Config:
    bot_token: str
    owner_id: int
    api_id: int
    api_hash: str
    user_session: str
    run_mode: str
    data_dir: str
    openai_api_key: str
    openai_model: str
    auto_reply_text: str
    auto_reply_enabled: bool
    mini_app_url: str

def load_config() -> Config:
    mode = os.getenv("RUN_MODE", "both").strip().lower()
    if mode not in {"business", "userbot", "both"}:
        raise RuntimeError("RUN_MODE must be business, userbot or both")
    token = os.getenv("BOT_TOKEN", "").strip()
    owner = os.getenv("OWNER_ID", "").strip()
    api_id = os.getenv("API_ID", "").strip()
    api_hash = os.getenv("API_HASH", "").strip()
    session = os.getenv("USER_SESSION", "").strip()
    if mode in {"business", "both"} and not token:
        raise RuntimeError("BOT_TOKEN is required for business mode")
    if not owner.isdigit():
        raise RuntimeError("OWNER_ID must be your numeric Telegram user ID")
    if mode in {"userbot", "both"} and not (api_id.isdigit() and api_hash and session):
        raise RuntimeError("API_ID, API_HASH and USER_SESSION are required for userbot mode")
    return Config(
        token, int(owner), int(api_id or 0), api_hash, session, mode,
        os.getenv("DATA_DIR", "./data"),
        os.getenv("OPENAI_API_KEY", "").strip(),
        os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip(),
        os.getenv("AUTO_REPLY_TEXT", "Привет! Сейчас не могу ответить, напишу позже."),
        os.getenv("AUTO_REPLY_ENABLED", "false").lower() == "true",
        os.getenv("MINI_APP_URL", "").strip().rstrip("/"),
    )
