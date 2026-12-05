import hashlib, hmac, json, time
from urllib.parse import parse_qsl
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from pathlib import Path

WEB_DIR = Path(__file__).resolve().parent.parent / 'webapp'

class NoteBody(BaseModel):
    text: str

class MuteBody(BaseModel):
    chat_id: int
    title: str = ''

class SettingBody(BaseModel):
    enabled: bool


def validate_init_data(init_data: str, bot_token: str, max_age: int = 86400):
    if not init_data or not bot_token:
        return None
    try:
        pairs = dict(parse_qsl(init_data, keep_blank_values=True))
        received_hash = pairs.pop('hash', '')
        auth_date = int(pairs.get('auth_date', '0'))
        if not received_hash or time.time() - auth_date > max_age or auth_date > time.time() + 60:
            return None
        data_check = '\n'.join(f'{k}={v}' for k, v in sorted(pairs.items()))
        secret = hmac.new(b'WebAppData', bot_token.encode(), hashlib.sha256).digest()
        calculated = hmac.new(secret, data_check.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(calculated, received_hash):
            return None
        user = json.loads(pairs.get('user', '{}'))
        return user if isinstance(user, dict) else None
    except Exception:
        return None


def create_app(cfg, store):
    app = FastAPI(title='SHERLOK GRAM Mini App')
    app.mount('/static', StaticFiles(directory=str(WEB_DIR)), name='static')

    async def owner_user(authorization: str = Header(default='')):
        raw = authorization.removeprefix('tma ').strip()
        user = validate_init_data(raw, cfg.bot_token)
        if not user or int(user.get('id', 0)) != cfg.owner_id:
            raise HTTPException(status_code=401, detail='Telegram authorization failed')
        return user

    @app.get('/')
    async def index():
        return FileResponse(WEB_DIR / 'index.html')

    @app.get('/health')
    async def health():
        return {'ok': True, 'app': 'SHERLOK GRAM'}

    @app.get('/api/state')
    async def state(user=__import__('fastapi').Depends(owner_user)):
        stats = await store.stats()
        mutes = await store.muted()
        archive = await store.recent_archive(30)
        notes = await store.get_notes(cfg.owner_id, 30)
        auto = await store.get_setting('auto_reply', str(cfg.auto_reply_enabled).lower())
        auto_text = await store.get_setting('auto_reply_text', cfg.auto_reply_text)
        return {
            'user': {'id': user.get('id'), 'first_name': user.get('first_name', 'Owner')},
            'stats': {**stats, 'archive_total': await store.archive_count(), 'active_mutes': len(mutes)},
            'mutes': [{'chat_id': c, 'title': t, 'created_at': d} for c,t,d in mutes],
            'archive': [{'chat_id': c, 'text': b, 'kind': k, 'created_at': d} for c,b,k,d in archive],
            'notes': [{'id': i, 'text': b, 'created_at': d} for i,b,d in notes],
            'settings': {'auto_reply': auto == 'true', 'auto_reply_text': auto_text}
        }

    @app.post('/api/notes')
    async def add_note(body: NoteBody, user=__import__('fastapi').Depends(owner_user)):
        text = body.text.strip()
        if not text or len(text) > 2000:
            raise HTTPException(400, 'Note must contain 1–2000 characters')
        await store.add_note(cfg.owner_id, text)
        return {'ok': True}

    @app.post('/api/mutes/on')
    async def mute_chat(body: MuteBody, user=__import__('fastapi').Depends(owner_user)):
        if body.chat_id == 0:
            raise HTTPException(400, 'Invalid chat ID')
        await store.mute(body.chat_id, body.title[:100])
        await store.inc('mute_on')
        return {'ok': True}

    @app.post('/api/mutes/off')
    async def unmute_chat(body: MuteBody, user=__import__('fastapi').Depends(owner_user)):
        await store.unmute(body.chat_id)
        await store.inc('mute_off')
        return {'ok': True}

    @app.post('/api/settings/auto-reply')
    async def set_auto_reply(body: SettingBody, user=__import__('fastapi').Depends(owner_user)):
        await store.set_setting('auto_reply', 'true' if body.enabled else 'false')
        return {'ok': True}

    @app.post('/api/settings/auto-reply-text')
    async def set_auto_reply_text(body: NoteBody, user=__import__('fastapi').Depends(owner_user)):
        text = body.text.strip()
        if not text or len(text) > 1000:
            raise HTTPException(400, 'Text must contain 1–1000 characters')
        await store.set_setting('auto_reply_text', text)
        return {'ok': True}

    return app
