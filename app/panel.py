from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, WebAppInfo, InlineKeyboardMarkup
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from .storage import Store
from .services import ask_ai, search_wikipedia

def make_router(owner_id: int, store: Store, cfg):
    router = Router()

    def owner(message):
        return bool(message.from_user and message.from_user.id == owner_id)

    @router.message(Command("start", "panel"))
    async def panel(message: Message):
        if not owner(message):
            return
        kb = InlineKeyboardBuilder()
        for label, data in [
            ("📊 Статистика", "stats"), ("🔕 Активные муты", "mutes"),
            ("🗂 Архив", "archive"), ("📝 Заметки", "notes"),
            ("🤖 AI", "aihelp"), ("⚙️ Настройки", "settings"),
        ]:
            kb.button(text=label, callback_data=data)
        kb.adjust(2)
        markup = kb.as_markup()
        if cfg.mini_app_url:
            markup.inline_keyboard.insert(0, [InlineKeyboardButton(
                text="🚀 Открыть Mini App",
                web_app=WebAppInfo(url=cfg.mini_app_url)
            )])
        await message.answer("🕵️ SHERLOK GRAM\nПанель управления", reply_markup=markup)

    @router.callback_query(F.data.in_({"stats","mutes","archive","notes","aihelp","settings"}))
    async def panel_actions(call: CallbackQuery):
        if not call.from_user or call.from_user.id != owner_id:
            await call.answer("Нет доступа", show_alert=True)
            return
        if call.data == "stats":
            s = await store.stats()
            await call.message.answer(
                "📊 Статистика\n"
                f"Сохранено сообщений: {s.get('archived',0)}\n"
                f"Команд мута: {s.get('mute_on',0)}\n"
                f"Снятий мута: {s.get('mute_off',0)}"
            )
        elif call.data == "mutes":
            rows = await store.muted()
            body = "\n".join(f"• {title or chat_id} (`{chat_id}`)" for chat_id,title,_ in rows) or "Активных мутов нет."
            await call.message.answer("🔕 Активные муты\n" + body)
        elif call.data == "archive":
            rows = await store.recent_archive()
            body = "\n\n".join(f"[{kind}] {text[:250]}" for _,text,kind,_ in rows) or "Архив пуст."
            await call.message.answer("🗂 Последние записи архива:\n" + body[:3900])
        elif call.data == "notes":
            rows = await store.get_notes(owner_id)
            body = "\n".join(f"{i}. {body}" for i,body,_ in rows) or "Заметок пока нет. Добавь через /note текст."
            await call.message.answer("📝 Заметки\n" + body[:3900])
        elif call.data == "aihelp":
            await call.message.answer("🤖 AI: отправь /ai вопрос. Нужен OPENAI_API_KEY.")
        else:
            auto = await store.get_setting("auto_reply", str(cfg.auto_reply_enabled).lower())
            await call.message.answer(
                "⚙️ Настройки\n"
                f"Автоответчик: {'включён' if auto == 'true' else 'выключен'}\n"
                "Включить: /autoreply_on\nВыключить: /autoreply_off\n"
                "Текст: /autoreply_text ваш текст"
            )
        await call.answer()

    @router.message(Command("note"))
    async def note(message: Message):
        if not owner(message): return
        body = (message.text or "").partition(" ")[2].strip()
        if not body:
            rows = await store.get_notes(owner_id)
            await message.answer("\n".join(f"{i}. {b}" for i,b,_ in rows) or "Заметок нет.")
        else:
            await store.add_note(owner_id, body)
            await message.answer("📝 Заметка сохранена.")

    @router.message(Command("ai"))
    async def ai(message: Message):
        if not owner(message): return
        prompt = (message.text or "").partition(" ")[2].strip()
        if not prompt:
            await message.answer("Формат: /ai твой вопрос")
            return
        try:
            answer = await ask_ai(cfg.openai_api_key, cfg.openai_model, prompt)
            await message.answer(answer)
        except Exception:
            await message.answer("Не удалось получить ответ AI. Проверь API-ключ и журнал Render.")

    @router.message(Command("search"))
    async def search(message: Message):
        if not owner(message): return
        query = (message.text or "").partition(" ")[2].strip()
        if not query:
            await message.answer("Формат: /search запрос")
            return
        try:
            await message.answer(await search_wikipedia(query), disable_web_page_preview=True)
        except Exception:
            await message.answer("Поиск временно недоступен.")

    @router.message(Command("autoreply_on"))
    async def autoreply_on(message: Message):
        if owner(message):
            await store.set_setting("auto_reply", "true")
            await message.answer("Автоответчик включён.")

    @router.message(Command("autoreply_off"))
    async def autoreply_off(message: Message):
        if owner(message):
            await store.set_setting("auto_reply", "false")
            await message.answer("Автоответчик выключен.")

    @router.message(Command("autoreply_text"))
    async def autoreply_text(message: Message):
        if not owner(message): return
        body = (message.text or "").partition(" ")[2].strip()
        if not body:
            await message.answer("Формат: /autoreply_text ваш текст")
            return
        await store.set_setting("auto_reply_text", body)
        await message.answer("Текст автоответчика сохранён.")

    return router
