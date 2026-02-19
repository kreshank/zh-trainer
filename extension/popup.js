const API = 'http://localhost:8000';
let current = null;

const loading = document.getElementById('loading');
const loadingMsg = document.getElementById('loadingMsg');
const error = document.getElementById('error');
const errorText = document.getElementById('errorText');
const retryBtn = document.getElementById('retryBtn');
const practice = document.getElementById('practice');
const feedback = document.getElementById('feedback');
const zhEl = document.getElementById('zh');
const pinyinEl = document.getElementById('pinyin');
const inputEl = document.getElementById('input');
const submitBtn = document.getElementById('submitBtn');
const scoreVal = document.getElementById('scoreVal');
const verdictEl = document.getElementById('verdict');
const modelTrans = document.getElementById('modelTrans');
const reasonsEl = document.getElementById('reasons');

function show(...panels) {
  [loading, error, practice, feedback].forEach(p => {
    p.classList.toggle('hidden', !panels.includes(p));
  });
}

function normalizeInput(text) {
  return (text || '').trim().replace(/\s+/g, ' ');
}

function setLoadingMessage(msg) {
  if (loadingMsg) loadingMsg.textContent = msg;
}

async function fetchNext() {
  show(loading);
  setLoadingMessage('Loading phrase…');
  try {
    const r = await fetch(`${API}/next`);
    if (!r.ok) {
      const errBody = await r.text();
      let detail = r.statusText;
      try {
        const j = JSON.parse(errBody);
        if (j.detail) detail = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail);
      } catch (_) {}
      throw new Error(`${r.status}: ${detail}`);
    }
    current = await r.json();
    zhEl.textContent = current.zh;
    pinyinEl.textContent = current.pinyin;
    inputEl.value = '';
    show(practice);
    inputEl.focus();
  } catch (e) {
    const isNetwork = e.name === 'TypeError' && (e.message.includes('fetch') || e.message.includes('Failed'));
    errorText.textContent = isNetwork
      ? 'Backend not running. Start the server (uvicorn backend.app:app).'
      : (e.message || 'Something went wrong.');
    show(error);
  }
}

async function onSubmit() {
  const raw = inputEl.value;
  const text = normalizeInput(raw);
  if (!text || !current) return;
  const origLabel = submitBtn.textContent;
  submitBtn.disabled = true;
  submitBtn.textContent = 'Submitting…';
  try {
    const r = await fetch(`${API}/score`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ phrase_id: current.id, user_translation: text }),
    });
    if (!r.ok) {
      const errBody = await r.text();
      let detail = r.statusText;
      try {
        const j = JSON.parse(errBody);
        if (j.detail) detail = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail);
      } catch (_) {}
      throw new Error(detail || errBody || 'Request failed');
    }
    const data = await r.json();
    scoreVal.textContent = `${Math.round(data.score * 100)}%`;
    verdictEl.textContent = data.verdict;
    modelTrans.textContent = data.model_translation || '';
    reasonsEl.innerHTML = (data.reasons || []).map(s => `<li>${escapeHtml(s)}</li>`).join('');
    current._lastTranslation = text;
    document.querySelectorAll('.gradeBtn').forEach(b => { b.disabled = false; });
    show(feedback);
  } catch (e) {
    errorText.textContent = e.message || 'Request failed';
    show(error);
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = origLabel;
  }
}

function escapeHtml(s) {
  const div = document.createElement('div');
  div.textContent = s;
  return div.innerHTML;
}

async function onGrade(grade) {
  if (!current || !current._lastTranslation) return;
  const btns = document.querySelectorAll('.gradeBtn');
  btns.forEach(b => b.disabled = true);
  show(loading);
  setLoadingMessage('Saving…');
  try {
    const r = await fetch(`${API}/grade`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        phrase_id: current.id,
        user_translation: current._lastTranslation,
        grade,
      }),
    });
    if (!r.ok) {
      const errBody = await r.text();
      let detail = r.statusText;
      try {
        const j = JSON.parse(errBody);
        if (j.detail) detail = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail);
      } catch (_) {}
      throw new Error(detail || errBody || 'Failed to save grade');
    }
    await fetchNext();
  } catch (e) {
    errorText.textContent = e.message || 'Failed to save grade. Check backend.';
    show(error);
    btns.forEach(b => b.disabled = false);
  }
}

const gradeKeys = { '1': 'again', '2': 'hard', '3': 'good', '4': 'easy' };

document.addEventListener('keydown', (e) => {
  if (feedback.classList.contains('hidden')) {
    if (e.target === inputEl && e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      onSubmit();
    }
    return;
  }
  const grade = gradeKeys[e.key];
  if (grade) {
    e.preventDefault();
    onGrade(grade);
  }
});

inputEl.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    onSubmit();
  }
});

retryBtn.addEventListener('click', fetchNext);
submitBtn.addEventListener('click', onSubmit);
document.querySelectorAll('.gradeBtn').forEach(btn => {
  btn.addEventListener('click', () => onGrade(btn.dataset.grade));
});

fetchNext();
