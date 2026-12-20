// In-page editor for the public pages. Loaded only for a signed-in System User (see base.html);
// the server (revoilo_landingpage.editor) allows only System Managers to load or save.
// Markers (templates/landing/*.html):
//   data-k="key"            text of the element is the value of `key`
//   data-attr="name"        ...or the value is this attribute (edited in the "Other text" panel)
//   data-panel              ...or edited in the "Other text" panel (option labels, messages, <title>)
//   data-list="key"         container of a list; children with data-item are its items
//   data-f="field"          a field of a list item (dict items); string items are the data-item itself
//   data-fixed              list whose items can be edited but not added or removed
//   data-edit-show          hidden block shown while editing
//   data-social="key"       footer social link
(() => {
  'use strict';
  const body = document.body;
  const PAGE = body.dataset.page, LANG = body.dataset.lang;
  if (!PAGE || !LANG) return;

  const T = {
    ar: {edit: 'تعديل الصفحة', save: 'حفظ', cancel: 'إلغاء', links: 'الروابط', texts: 'نصوص أخرى',
      saving: 'جارٍ الحفظ…', add: '+ إضافة', remove: 'حذف', failed: 'تعذّر الحفظ', lastItem: 'لا يمكن حذف آخر عنصر',
      linksTitle: 'روابط الحسابات (اتركه فارغًا لإخفاء الأيقونة)', textsTitle: 'نصوص لا تظهر مباشرة في الصفحة'},
    en: {edit: 'Edit page', save: 'Save', cancel: 'Cancel', links: 'Links', texts: 'Other text',
      saving: 'Saving…', add: '+ Add', remove: 'Remove', failed: 'Could not save', lastItem: 'The last item can’t be removed',
      linksTitle: 'Account links (leave empty to hide the icon)', textsTitle: 'Text that isn’t shown directly on the page'},
  }[LANG];
  const SOCIAL = [['linkedin', 'LinkedIn'], ['x', 'X'], ['instagram', 'Instagram'], ['tiktok', 'TikTok']];
  const MULTILINE = new Set(['body', 'a', 'text', 'lead', 'desc']);
  const API = '/api/method/revoilo_landingpage.editor.';

  let data = null, editing = false, dirty = false, socialTouched = false;
  const editables = [];

  // ---------- bar ----------
  const bar = document.createElement('div');
  bar.id = 'lp-editor-bar';
  bar.dir = LANG === 'ar' ? 'rtl' : 'ltr';
  bar.className = 'lp-ed';
  const button = (act, label, hidden) => {
    const b = document.createElement('button');
    b.type = 'button'; b.dataset.act = act; b.textContent = label; b.hidden = !!hidden;
    bar.appendChild(b); return b;
  };
  const bEdit = button('edit', T.edit);
  const bSave = button('save', T.save, true);
  const bCancel = button('cancel', T.cancel, true);
  const bLinks = button('links', T.links, true);
  const bTexts = button('texts', T.texts, true);
  const msg = document.createElement('span');
  msg.id = 'lp-editor-msg'; msg.setAttribute('role', 'status');
  bar.appendChild(msg);
  const panel = document.createElement('div');
  panel.id = 'lp-editor-panel'; panel.className = 'lp-ed'; panel.hidden = true; panel.dir = bar.dir;

  const say = (text, isError) => { msg.textContent = text || ''; msg.classList.toggle('lp-ed-error', !!isError); };

  // ---------- server ----------
  async function load() {
    const r = await fetch(`${API}get_page?page=${PAGE}&lang=${LANG}`, {credentials: 'same-origin', headers: {Accept: 'application/json'}});
    if (!r.ok) return null; // not an editor
    return (await r.json()).message;
  }

  function serverMessage(json) {
    try {
      const list = JSON.parse(json._server_messages || '[]').map(m => JSON.parse(m).message);
      if (list.length) return list.join(' ').replace(/<[^>]+>/g, '');
    } catch (e) { /* fall through */ }
    const ex = json.exception || json.exc_type || '';
    return String(ex).replace(/^[\w.]+Error:\s*/, '') || T.failed;
  }

  // ---------- reading values ----------
  const clean = (s, multiline) => {
    s = String(s || '').replace(/\u00a0/g, ' ').replace(/\r/g, '');
    if (!multiline) return s.replace(/\s+/g, ' ').trim();
    return s.split('\n').map(l => l.replace(/[ \t]+/g, ' ').trim()).join('\n').replace(/\n{3,}/g, '\n\n').trim();
  };
  const fieldOf = key => key.split('.').pop();
  const readEl = (el, field) => {
    if (el.dataset.attr) return el.getAttribute(el.dataset.attr) || '';
    if (el.hasAttribute('data-panel')) return clean(el.textContent, false);
    return clean(el.innerText, MULTILINE.has(field));
  };

  function collect() {
    body.classList.add('lp-collecting'); // hides the × buttons so innerText doesn't include them
    try { return collectNow(); } finally { body.classList.remove('lp-collecting'); }
  }

  function collectNow() {
    const content = {};
    document.querySelectorAll('[data-k]').forEach(el => {
      const key = el.dataset.k;
      if (!(key in content)) content[key] = readEl(el, fieldOf(key));
    });
    document.querySelectorAll('[data-list]').forEach(list => {
      const key = list.dataset.list;
      const items = [...list.children].filter(c => c.hasAttribute('data-item'));
      content[key] = items.map(item => {
        const fields = [...item.querySelectorAll('[data-f]')];
        if (!fields.length) return readEl(item, fieldOf(key));
        const out = {};
        fields.forEach(f => { out[f.dataset.f] = readEl(f, f.dataset.f); });
        return out;
      });
    });
    // Send only what changed, so an untouched key can never be overwritten by a DOM quirk.
    const changed = {};
    Object.keys(content).forEach(k => {
      if (data.content[k] !== undefined && JSON.stringify(content[k]) !== JSON.stringify(data.content[k])) changed[k] = content[k];
    });
    return changed;
  }

  // ---------- edit mode ----------
  const plaintext = (() => { const d = document.createElement('div'); d.contentEditable = 'plaintext-only'; return d.contentEditable === 'plaintext-only'; })();

  function makeEditable(el, field) {
    el.contentEditable = plaintext ? 'plaintext-only' : 'true';
    el.dataset.edField = field;
    el.spellcheck = true;
    editables.push(el);
  }

  function markEditables(root) {
    root.querySelectorAll('[data-k]').forEach(el => {
      if (el.dataset.attr || el.hasAttribute('data-panel') || el.hasAttribute('data-list')) return;
      if (el.isContentEditable) return;
      makeEditable(el, fieldOf(el.dataset.k));
    });
    root.querySelectorAll('[data-list]').forEach(list => {
      [...list.children].filter(c => c.hasAttribute('data-item')).forEach(item => {
        const fields = [...item.querySelectorAll('[data-f]')];
        if (!fields.length) { if (!item.isContentEditable) makeEditable(item, fieldOf(list.dataset.list)); return; }
        fields.forEach(f => { if (!f.dataset.attr && !f.isContentEditable) makeEditable(f, f.dataset.f); });
      });
    });
  }

  function removeControl(item) {
    const list = item.parentElement;
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'lp-ed lp-ed-remove'; b.textContent = '×';
    b.title = T.remove; b.setAttribute('aria-label', T.remove); b.contentEditable = 'false';
    b.addEventListener('click', e => {
      e.preventDefault(); e.stopPropagation();
      const items = [...list.children].filter(c => c.hasAttribute('data-item'));
      if (items.length <= 1) { say(T.lastItem, true); return; }
      item.remove(); renumber(list); setDirty();
    });
    item.appendChild(b);
  }

  function renumber(list) {
    if (list.dataset.list !== 'sections') return;
    [...list.children].filter(c => c.hasAttribute('data-item')).forEach((s, i) => {
      s.id = `s${i + 1}`;
      const n = s.querySelector('[data-num]'); if (n) n.textContent = `${i + 1}. `;
    });
  }

  function listControls() {
    document.querySelectorAll('[data-list]').forEach(list => {
      if (list.hasAttribute('data-fixed')) return;
      [...list.children].filter(c => c.hasAttribute('data-item')).forEach(removeControl);
      const add = document.createElement('button');
      add.type = 'button'; add.className = 'lp-ed lp-ed-add'; add.dataset.for = list.dataset.list; add.textContent = T.add;
      add.addEventListener('click', e => {
        e.preventDefault();
        const items = [...list.children].filter(c => c.hasAttribute('data-item'));
        const copy = items[items.length - 1].cloneNode(true);
        copy.querySelectorAll('.lp-ed-remove').forEach(x => x.remove());
        copy.querySelectorAll('[contenteditable]').forEach(x => x.removeAttribute('contenteditable'));
        copy.removeAttribute('contenteditable');
        if (copy.tagName === 'DETAILS') copy.open = true;
        list.appendChild(copy);
        markEditables(list); removeControl(copy); renumber(list); setDirty();
        const first = copy.isContentEditable ? copy : copy.querySelector('[contenteditable]');
        if (first) { first.focus(); const r = document.createRange(); r.selectNodeContents(first); const s = getSelection(); s.removeAllRanges(); s.addRange(r); }
      });
      list.insertAdjacentElement('afterend', add);
    });
  }

  function enter() {
    editing = true;
    body.classList.add('lp-editing');
    document.querySelectorAll('[data-edit-show]').forEach(el => { el.hidden = false; });
    document.querySelectorAll('[data-empty]').forEach(el => { el.hidden = false; });
    document.querySelectorAll('[data-list] > details').forEach(d => { d.open = true; });
    markEditables(document);
    listControls();
    [bSave, bCancel, bLinks, bTexts].forEach(b => { b.hidden = false; });
    bEdit.hidden = true;
    body.style.paddingBottom = `${bar.offsetHeight + 32}px`;
  }

  function setDirty() { dirty = true; say(''); }

  // ---------- panels ----------
  function openPanel(kind) {
    if (!panel.hidden && panel.dataset.kind === kind) { panel.hidden = true; return; }
    panel.dataset.kind = kind; panel.innerHTML = '';
    const h = document.createElement('p'); h.className = 'lp-ed-title';
    h.textContent = kind === 'links' ? T.linksTitle : T.textsTitle; panel.appendChild(h);
    const row = (label, value, onInput, name) => {
      const l = document.createElement('label');
      const s = document.createElement('span'); s.textContent = label; l.appendChild(s);
      const i = document.createElement('input'); i.type = kind === 'links' ? 'url' : 'text'; i.value = value;
      if (name) i.name = name;
      i.dir = kind === 'links' ? 'ltr' : 'auto';
      i.addEventListener('input', () => { onInput(i.value); setDirty(); });
      l.appendChild(i); panel.appendChild(l);
    };
    if (kind === 'links') {
      SOCIAL.forEach(([key, label]) => row(label, data.social[key] || '', v => { data.social[key] = v; socialTouched = true; }, key));
    } else {
      document.querySelectorAll('[data-k][data-attr], [data-k][data-panel]').forEach(el => {
        if (el.closest('[data-list]') && !el.hasAttribute('data-list')) return;
        row(el.dataset.k, readEl(el, fieldOf(el.dataset.k)), v => {
          document.querySelectorAll(`[data-k="${CSS.escape(el.dataset.k)}"]`).forEach(t => {
            if (t.dataset.attr) t.setAttribute(t.dataset.attr, v); else t.textContent = v;
          });
        });
      });
    }
    panel.hidden = false;
  }

  // ---------- save ----------
  async function save() {
    const content = collect();
    const form = new URLSearchParams({page: PAGE, lang: LANG, content: JSON.stringify(content)});
    if (socialTouched) form.set('social', JSON.stringify(data.social));
    bSave.disabled = true; say(T.saving);
    try {
      const r = await fetch(`${API}save_page`, {
        method: 'POST', body: form, credentials: 'same-origin',
        headers: {Accept: 'application/json', 'X-Frappe-CSRF-Token': data.csrf_token},
      });
      const json = await r.json().catch(() => ({}));
      if (!r.ok) { say(serverMessage(json), true); return; }
      dirty = false;
      location.reload();
    } catch (e) {
      say(T.failed, true);
    } finally {
      bSave.disabled = false;
    }
  }

  // ---------- events ----------
  const inEditor = t => t.closest && t.closest('.lp-ed');

  document.addEventListener('click', e => {
    if (!editing || inEditor(e.target)) return;
    // Keep clicks for editing: no navigation, no form actions, no <details> toggling, no label focus jumps.
    if (e.target.closest('a, button, summary, label')) e.preventDefault();
  }, true);
  document.addEventListener('submit', e => { if (editing) { e.preventDefault(); e.stopImmediatePropagation(); } }, true);

  document.addEventListener('keydown', e => {
    const el = e.target;
    if (!editing || !el.isContentEditable || inEditor(el)) return;
    const field = el.dataset.edField;
    if (e.key === 'Enter' && !MULTILINE.has(field)) { e.preventDefault(); return; }
    if (e.key === ' ' && el.closest('summary, button')) { e.preventDefault(); document.execCommand('insertText', false, ' '); }
  }, true);

  document.addEventListener('paste', e => {
    const el = e.target.closest && e.target.closest('[contenteditable]');
    if (!editing || !el || inEditor(el)) return;
    e.preventDefault();
    let text = (e.clipboardData || window.clipboardData).getData('text/plain') || '';
    if (!MULTILINE.has(el.dataset.edField)) text = text.replace(/\s+/g, ' ');
    document.execCommand('insertText', false, text);
    setDirty();
  }, true);

  document.addEventListener('input', e => { if (editing && !inEditor(e.target)) setDirty(); }, true);

  window.addEventListener('beforeunload', e => { if (dirty) { e.preventDefault(); e.returnValue = ''; } });

  bEdit.addEventListener('click', enter);
  bSave.addEventListener('click', save);
  bCancel.addEventListener('click', () => { dirty = false; location.reload(); });
  bLinks.addEventListener('click', () => openPanel('links'));
  bTexts.addEventListener('click', () => openPanel('texts'));

  load().then(result => {
    if (!result) return;
    data = result;
    document.body.appendChild(panel);
    document.body.appendChild(bar);
  }).catch(() => {});
})();
