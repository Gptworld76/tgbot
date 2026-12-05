import logging
from aiogram import Bot, Dispatcher
from aiogram.types import Message, BusinessConnection, MenuButtonWebApp, WebAppInfo
from aiogram.enums import ChatType
from .storage import Store
from .panel import make_router

log = logging.getLogger(__name__)

async def run_business(cfg, store: Store):
    bot = Bot(token=cfg.bot_token)
    dp = Dispatcher()
    dp.include_router(make_router(cfg.owner_id, store, cfg))
    if cfg.mini_app_url:
        try:
            await bot.set_chat_menu_button(
                menu_button=MenuButtonWebApp(text="SHERLOK", web_app=WebAppInfo(url=cfg.mini_app_url))
            )
        except Exception:
            log.exception("Could not set Mini App menu button")

    @dp.business_message()
    async def business_messages(message: Message):
        if not message.business_connection_id or message.chat.type != ChatType.PRIVATE:
            return
        # Persist incoming content before any deletion so the owner can inspect it later.
        body = message.text or message.caption or "[медиа без текста]"
        await store.save_message(message.chat.id, message.message_id,
                                 message.from_user.id if message.from_user else 0, body, "business")
        if await store.is_muted(message.chat.id):
            try:
                await bot.delete_business_messages(
                    business_connection_id=message.business_connection_id,
                    chat_id=message.chat.id, message_ids=[message.message_id])
            except Exception:
                log.exception("Business delete failed; check granted rights")

        enabled = await store.get_setting("auto_reply", str(cfg.auto_reply_enabled).lower())
        if enabled == "true" and message.from_user and message.from_user.id != cfg.owner_id:
            reply = await store.get_setting("auto_reply_text", cfg.auto_reply_text)
            try:
                await bot.send_message(
                    chat_id=message.chat.id, text=reply,
                    business_connection_id=message.business_connection_id)
            except Exception:
                log.exception("Business auto-reply failed")

    @dp.business_connection()
    async def business_connection(connection: BusinessConnection):
        log.info("Business connection update: %s", connection.id)

    log.info("Business bot polling started")
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
