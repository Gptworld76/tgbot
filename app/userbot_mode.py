import logging
from datetime import datetime
from telethon import TelegramClient, events
from telethon.sessions import StringSession
from .services import ask_ai, search_wikipedia

log = logging.getLogger(__name__)

def stamp():
    return datetime.now().astimezone().strftime("%d.%m.%Y %H:%M:%S")

HELP = (
    "🕵️ SHERLOK GRAM — команды\n"
    ".mute / .muteoff — локальное автоудаление входящих в этом ЛС\n"
    ".obxodmute — справка по локальной обработке (не обходит ограничения Telegram)\n"
    ".calc 2+2 — калькулятор\n"
    ".rev текст — переворот текста\n"
    ".mock текст — сАмОкАпС\n"
    ".af текст — оформление в моноширинный блок\n"
    ".note текст — сохранить заметку; .notes — список\n"
    ".ai вопрос — нейросеть (нужен OPENAI_API_KEY)\n"
    ".search запрос — поиск по Википедии\n"
    ".tr — расшифровать голосовое в ответе (нужен OPENAI_API_KEY)\n"
    ".archive — последние сохранённые записи\n"
    ".help — справка"
)

def safe_calc(expr):
    import ast, operator
    ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
           ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
           ast.Mod: operator.mod, ast.Pow: operator.pow, ast.USub: operator.neg,
           ast.UAdd: operator.pos}
    def walk(node):
        if isinstance(node, ast.Expression): return walk(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float): return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in ops:
            a, b = walk(node.left), walk(node.right)
            if isinstance(node.op, ast.Pow) and abs(b) > 8: raise ValueError("Слишком большая степень")
            result = ops[type(node.op)](a, b)
            if abs(result) > 10**15: raise ValueError("Слишком большой результат")
            return result
        if isinstance(node, ast.UnaryOp) and type(node.op) in ops: return ops[type(node.op)](walk(node.operand))
        raise ValueError("Недопустимое выражение")
    if len(expr) > 100: raise ValueError("Слишком длинное выражение")
    return walk(ast.parse(expr, mode="eval"))

async def run_userbot(cfg, store):
    client = TelegramClient(StringSession(cfg.user_session), cfg.api_id, cfg.api_hash)

    @client.on(events.NewMessage(outgoing=True))
    async def owner_commands(event):
        if event.sender_id != cfg.owner_id or not event.is_private:
            return
        raw = (event.raw_text or "").strip()
        if not raw.startswith("."):
            return
        command, _, arg = raw.partition(" ")
        arg = arg.strip()

        if command == ".mute":
            chat = await event.get_chat()
            title = getattr(chat, "first_name", None) or getattr(chat, "title", "") or str(event.chat_id)
            if await store.is_muted(event.chat_id):
                await event.reply("🔕 Мут уже включён.")
                return
            await store.mute(event.chat_id, title)
            await store.inc("mute_on")
            await event.reply(
                "🔕 **Мут включён**\n"
                f"💬 **Чат:** {title}\n"
                f"◷ `{stamp()}`\n\n"
                "Снять — ещё раз напиши в том чате `.muteoff`", parse_mode="md")
        elif command == ".muteoff":
            await store.unmute(event.chat_id)
            await store.inc("mute_off")
            await event.reply(
                "🔔 **Мут снят**\n"
                f"💬 **Чат:** {getattr(await event.get_chat(), 'first_name', None) or event.chat_id}\n"
                f"◷ `{stamp()}`", parse_mode="md")
        elif command == ".obxodmute":
            await event.reply("Команда показывает локальный статус обработки. Она не обходит блокировки, муты, антиспам или модерацию Telegram.")
        elif command == ".calc":
            try: await event.reply(f"🧮 {safe_calc(arg)}")
            except Exception as exc: await event.reply(f"Ошибка вычисления: {exc}")
        elif command == ".rev":
            await event.reply(arg[::-1] if arg else "Формат: .rev текст")
        elif command == ".mock":
            await event.reply("".join(c.upper() if i % 2 else c.lower() for i, c in enumerate(arg)) if arg else "Формат: .mock текст")
        elif command == ".af":
            await event.reply(f"```{arg}```" if arg else "Формат: .af текст", parse_mode="md")
        elif command == ".note":
            if not arg: await event.reply("Формат: .note текст"); return
            await store.add_note(cfg.owner_id, arg)
            await event.reply("📝 Заметка сохранена.")
        elif command == ".notes":
            rows = await store.get_notes(cfg.owner_id)
            await event.reply("\n".join(f"{i}. {body}" for i, body, _ in rows) or "Заметок пока нет.")
        elif command == ".ai":
            if not arg: await event.reply("Формат: .ai вопрос"); return
            try: await event.reply(await ask_ai(cfg.openai_api_key, cfg.openai_model, arg))
            except Exception: await event.reply("AI недоступен. Проверь OPENAI_API_KEY и логи.")
        elif command == ".search":
            if not arg: await event.reply("Формат: .search запрос"); return
            try: await event.reply(await search_wikipedia(arg), link_preview=False)
            except Exception: await event.reply("Поиск временно недоступен.")
        elif command == ".archive":
            rows = await store.recent_archive(10)
            result = "\n\n".join(f"[{kind}] {body[:220]}" for _, body, kind, _ in rows)
            await event.reply(("🗂 Архив:\n" + result)[:3900] if result else "Архив пуст.")
        elif command == ".tr":
            reply = await event.get_reply_message()
            if not reply or not (reply.voice or reply.audio):
                await event.reply("Ответь командой .tr на голосовое или аудиофайл.")
                return
            if not cfg.openai_api_key:
                await event.reply("Для распознавания добавь OPENAI_API_KEY в Render.")
                return
            import tempfile, os, httpx
            status = await event.reply("🎧 Распознаю аудио…")
            path = None
            try:
                with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as f: path = f.name
                await client.download_media(reply, file=path)
                headers = {"Authorization": f"Bearer {cfg.openai_api_key}"}
                async with httpx.AsyncClient(timeout=90) as http:
                    with open(path, "rb") as audio:
                        resp = await http.post("https://api.openai.com/v1/audio/transcriptions",
                            headers=headers, data={"model": "whisper-1"}, files={"file": ("voice.ogg", audio, "audio/ogg")})
                    resp.raise_for_status()
                    transcript = resp.json().get("text", "")
                await status.edit("📝 " + (transcript or "Не удалось распознать речь."))
            except Exception:
                await status.edit("Не удалось распознать аудио. Проверь ключ и формат файла.")
                log.exception("Transcription failed")
            finally:
                if path and os.path.exists(path): os.remove(path)
        elif command == ".help":
            await event.reply(HELP)

    @client.on(events.NewMessage(incoming=True))
    async def incoming(event):
        if not event.is_private or event.sender_id == cfg.owner_id:
            return
        body = event.raw_text or "[медиа без текста]"
        await store.save_message(event.chat_id, event.id, event.sender_id, body, "userbot")
        if await store.is_muted(event.chat_id):
            try: await event.delete()
            except Exception: log.exception("Could not delete muted incoming message")

    @client.on(events.MessageEdited(incoming=True))
    async def edited(event):
        if event.is_private and event.sender_id != cfg.owner_id:
            await store.save_message(event.chat_id, event.id, event.sender_id,
                                     event.raw_text or "[изменённое медиа]", "edited")

    @client.on(events.MessageDeleted())
    async def deleted(event):
        # Telegram may not provide enough context for every deletion update.
        await store.inc("delete_updates")

    log.info("Starting Userbot")
    await client.start()
    me = await client.get_me()
    if me.id != cfg.owner_id:
        await client.disconnect()
        raise RuntimeError(f"USER_SESSION belongs to {me.id}, OWNER_ID is {cfg.owner_id}")
    log.info("Userbot authorized as %s (%s)", me.username or me.first_name, me.id)
    await client.run_until_disconnected()
