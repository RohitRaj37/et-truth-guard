const API_URL = 'http://127.0.0.1:8000/analyze';
const MAX_PAGE_CHARS = 20000;

const btn = document.getElementById('analyzeBtn');
const result = document.getElementById('result');
const errorBox = document.getElementById('error');
const scoreEl = document.getElementById('score');
const bar = document.getElementById('riskBar');
const levelEl = document.getElementById('level');
const explanationEl = document.getElementById('explanation');

function showError(message) {
  errorBox.textContent = message;
  errorBox.style.display = 'block';
}

function hideError() {
  errorBox.style.display = 'none';
}

function setLoading(loading) {
  btn.disabled = loading;
  btn.innerText = loading ? 'Analyzing Claims...' : 'Re-Analyze Page';
}

async function getPageContent() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab || !tab.id) {
    throw new Error('No active tab available.');
  }
  const injected = await chrome.scripting.executeScript({
    target: { tabId: tab.id },
    func: () => ({
      title: document.title,
      url: window.location.href,
      text: document.body.innerText || '',
    }),
  });
  const { title, url, text } = injected[0].result;
  if (!text.trim()) {
    throw new Error('No readable text found on this page.');
  }
  return {
    title,
    url,
    text: text.slice(0, MAX_PAGE_CHARS),
  };
}

btn.addEventListener('click', async () => {
  hideError();
  result.style.display = 'none';
  setLoading(true);

  try {
    const { title, url, text } = await getPageContent();
    const response = await fetch(API_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, url, title }),
    });

    if (!response.ok) {
      const detail = await response.json().catch(() => ({}));
      throw new Error(detail.detail || `Server error (HTTP ${response.status}). Is main.py running?`);
    }

    const data = await response.json();
    const score = Math.max(0, Math.min(100, Number(data.score)));

    result.style.display = 'block';
    scoreEl.innerText = score;
    bar.style.width = score + '%';
    bar.style.backgroundColor = score > 70 ? '#4caf50' : score > 40 ? '#ffc107' : '#f44336';
    levelEl.innerText = data.level;
    explanationEl.innerText = data.explanation;
  } catch (error) {
    showError(error.message || 'Connection failed. Is main.py running?');
  } finally {
    setLoading(false);
  }
});
