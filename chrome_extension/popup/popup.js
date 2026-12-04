/**
 * Detex Chrome Extension — Popup Logic.
 *
 * Quick scan: paste text → call API → show result.
 * Login/logout via detex.ai.
 */

const scanInput = document.getElementById('scanInput');
const wordCount = document.getElementById('wordCount');
const scanBtn = document.getElementById('scanBtn');
const loginBtn = document.getElementById('loginBtn');
const humanizeBtn = document.getElementById('humanizeBtn');
const newScanBtn = document.getElementById('newScanBtn');

const loginSection = document.getElementById('loginSection');
const scanSection = document.getElementById('scanSection');
const resultSection = document.getElementById('resultSection');
const loadingSection = document.getElementById('loadingSection');

const authStatus = document.getElementById('authStatus');
const authLabel = document.getElementById('authLabel');

const scoreCircle = document.getElementById('scoreCircle');
const scoreValue = document.getElementById('scoreValue');
const resultLabel = document.getElementById('resultLabel');
const resultConfidence = document.getElementById('resultConfidence');

// ═══════════════════════════════
// Init
// ═══════════════════════════════

document.addEventListener('DOMContentLoaded', async () => {
  const token = await getAuth();
  if (token) {
    showAuthenticated();
  } else {
    showUnauthenticated();
  }
});

async function getAuth() {
  return new Promise((resolve) => {
    chrome.runtime.sendMessage({ type: 'GET_AUTH' }, (response) => {
      resolve(response?.token || null);
    });
  });
}

function showAuthenticated() {
  loginSection.classList.add('hidden');
  scanSection.classList.remove('hidden');
  authStatus.classList.add('active');
  authLabel.textContent = 'Connected';
}

function showUnauthenticated() {
  loginSection.classList.remove('hidden');
  scanSection.classList.add('hidden');
  resultSection.classList.add('hidden');
  authStatus.classList.remove('active');
  authLabel.textContent = 'Not logged in';
}

// ═══════════════════════════════
// Word Count
// ═══════════════════════════════

scanInput.addEventListener('input', () => {
  const text = scanInput.value.trim();
  const words = text ? text.split(/\s+/).length : 0;
  wordCount.textContent = `${words} words`;
  scanBtn.disabled = words < 10;
});

// ═══════════════════════════════
// Scan
// ═══════════════════════════════

scanBtn.addEventListener('click', async () => {
  const text = scanInput.value.trim();
  if (!text) return;

  scanSection.classList.add('hidden');
  resultSection.classList.add('hidden');
  loadingSection.classList.remove('hidden');

  chrome.runtime.sendMessage({ type: 'SCAN_TEXT', text }, (response) => {
    loadingSection.classList.add('hidden');

    if (response?.success) {
      showResult(response.result);
    } else {
      alert(response?.error || 'Scan failed. Please try again.');
      scanSection.classList.remove('hidden');
    }
  });
});

function showResult(result) {
  const score = result.ai_percentage || 0;
  const classification = result.classification || 'unknown';
  const confidence = result.confidence || 'low';

  scoreValue.textContent = `${Math.round(score)}%`;

  scoreCircle.className = 'score-circle';
  if (score <= 30) scoreCircle.classList.add('human');
  else if (score <= 60) scoreCircle.classList.add('mixed');
  else scoreCircle.classList.add('ai');

  const labels = {
    human: 'Human Written',
    ai: 'AI Detected',
    mixed: 'Mixed Content',
    ai_paraphrased: 'AI-Paraphrased',
  };
  resultLabel.textContent = labels[classification] || classification;
  resultConfidence.textContent = `${confidence} confidence`;

  resultSection.classList.remove('hidden');
}

// ═══════════════════════════════
// Actions
// ═══════════════════════════════

loginBtn.addEventListener('click', () => {
  chrome.tabs.create({ url: 'https://detex.ai/login' });
});

humanizeBtn.addEventListener('click', () => {
  chrome.tabs.create({ url: 'https://detex.ai/humanize' });
});

newScanBtn.addEventListener('click', () => {
  resultSection.classList.add('hidden');
  scanSection.classList.remove('hidden');
  scanInput.value = '';
  wordCount.textContent = '0 words';
  scanBtn.disabled = true;
});
