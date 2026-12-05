const tg=window.Telegram?.WebApp;tg?.ready();tg?.expand();
const $=id=>document.getElementById(id);let state=null;
function toast(t){const e=$('toast');e.textContent=t;e.classList.add('show');setTimeout(()=>e.classList.remove('show'),2400)}
function auth(){return tg?.initData||''}
async function api(path,method='GET',body){const r=await fetch(path,{method,headers:{'Content-Type':'application/json','Authorization':'tma '+auth()},body:body?JSON.stringify(body):undefined});if(!r.ok){let d={};try{d=await r.json()}catch{};throw Error(d.detail||'Ошибка API '+r.status)}return r.json()}
function esc(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function render(){if(!state)return; $('owner').textContent=state.user.first_name||'владелец';$('s-archived').textContent=state.stats.archive_total??0;$('s-mutes').textContent=state.stats.active_mutes??0;$('s-on').textContent=state.stats.mute_on??0;$('s-off').textContent=state.stats.mute_off??0;$('auto').checked=state.settings.auto_reply;$('autoText').value=state.settings.auto_reply_text||'';
$('mutesList').innerHTML=state.mutes.map(m=>`<div class="item"><button data-unmute="${m.chat_id}">Снять</button><b>${esc(m.title||m.chat_id)}</b><p>ID: ${m.chat_id}</p><small>${esc(m.created_at)}</small></div>`).join('')||'<div class="item muted">Активных мутов нет</div>';
renderArchive();$('notesList').innerHTML=state.notes.map(n=>`<div class="item"><p>${esc(n.text)}</p><small>${esc(n.created_at)}</small></div>`).join('')||'<div class="item muted">Заметок пока нет</div>';
}
function renderArchive(){const q=$('archiveSearch').value.toLowerCase();const rows=(state?.archive||[]).filter(a=>(a.text||'').toLowerCase().includes(q));$('archiveList').innerHTML=rows.map(a=>`<div class="item"><b>${esc(a.kind)} · ${a.chat_id}</b><p>${esc(a.text)}</p><small>${esc(a.created_at)}</small></div>`).join('')||'<div class="item muted">Записей не найдено</div>'}
async function refresh(){try{state=await api('/api/state');render()}catch(e){toast(e.message);if(!auth())toast('Открой Mini App из Telegram, не через браузер')}}
$('tabs').addEventListener('click',e=>{const b=e.target.closest('button[data-tab]');if(!b)return;document.querySelectorAll('nav button').forEach(x=>x.classList.toggle('active',x===b));document.querySelectorAll('.page').forEach(x=>x.classList.toggle('active',x.id===b.dataset.tab))});
$('refresh').onclick=refresh;$('archiveSearch').oninput=renderArchive;
$('auto').onchange=async e=>{try{await api('/api/settings/auto-reply','POST',{enabled:e.target.checked});toast('Настройка сохранена')}catch(err){toast(err.message);e.target.checked=!e.target.checked}};
$('saveAutoText').onclick=async()=>{try{await api('/api/settings/auto-reply-text','POST',{text:$('autoText').value});toast('Текст автоответа сохранён')}catch(e){toast(e.message)}};
$('addNote').onclick=async()=>{try{await api('/api/notes','POST',{text:$('noteText').value});$('noteText').value='';toast('Заметка добавлена');await refresh()}catch(e){toast(e.message)}};
$('addMute').onclick=async()=>{const id=Number($('muteId').value);if(!Number.isSafeInteger(id)||!id){toast('Введи корректный chat ID');return}try{await api('/api/mutes/on','POST',{chat_id:id,title:$('muteTitle').value});$('muteId').value='';$('muteTitle').value='';toast('Мут добавлен');await refresh()}catch(e){toast(e.message)}};
$('mutesList').onclick=async e=>{const b=e.target.closest('[data-unmute]');if(!b)return;try{await api('/api/mutes/off','POST',{chat_id:Number(b.dataset.unmute)});toast('Мут снят');await refresh()}catch(err){toast(err.message)}};
refresh();
