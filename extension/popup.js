const API = 'http://localhost:8000';
let current = null;

const loading = document.getElementById('loading');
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

async function fetchNext() {
  show(loading);
  try {
    const r = await fetch(`${API}/next`);
    if (!r.ok) throw new Error(r.statusText || 'Backend error');
    current = await r.json();
    zhEl.textContent = current.zh;
    pinyinEl.textContent = current.pinyin;
    inputEl.value = '';
    show(practice);
    inputEl.focus();
  } catch (e) {
    errorText.textContent = e.message || 'Cannot reach backend. Start the server.';
    show(error);
  }
}

async function onSubmit() {
  const text = inputEl.value.trim();
  if (!text || !current) return;
  submitBtn.disabled = true;
  try {
    const r = await fetch(`${API}/score`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ phrase_id: current.id, user_translation: text }),
    });
    if (!r.ok) throw new Error(await r.text());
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
    if (!r.ok) throw new Error(await r.text());
    await fetchNext();
  } catch (e) {
    errorText.textContent = e.message || 'Failed to save grade';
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
