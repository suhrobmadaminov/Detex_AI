/**
 * Detex Chrome Extension — Background Service Worker.
 *
 * Handles API calls, context menu creation, and auth token management.
 */

const API_BASE = 'https://api.detex.ai';

// ═══════════════════════════════
// Context Menu
// ═══════════════════════════════

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: 'detex-scan',
    title: 'Scan with Detex',
    contexts: ['selection'],
  });
});

chrome.contextMenus.onClicked.addListener(async (info, tab) => {
  if (info.menuItemId === 'detex-scan' && info.selectionText) {
    const text = info.selectionText.trim();
    if (text.split(/\s+/).length < 10) {
      chrome.notifications.create({
        type: 'basic',
        iconUrl: 'icons/icon128.png',
        title: 'Detex',
        message: 'Please select at least 10 words for scanning.',
      });
      return;
    }

    try {
      const result = await scanText(text);
      chrome.notifications.create({
        type: 'basic',
        iconUrl: 'icons/icon128.png',
        title: `Detex: ${result.classification}`,
        message: `AI Probability: ${result.ai_percentage}% | Confidence: ${result.confidence}`,
      });
    } catch (error) {
      chrome.notifications.create({
        type: 'basic',
        iconUrl: 'icons/icon128.png',
        title: 'Detex — Error',
        message: 'Failed to scan text. Please try again.',
      });
    }
  }
});

// ═══════════════════════════════
// API Functions
// ═══════════════════════════════

// Use chrome.storage.session for tokens when available (MV3),
// falling back to chrome.storage.local for older environments.
const tokenStorage = chrome.storage.session || chrome.storage.local;

function parseJwtExpiry(token) {
  try {
    const payload = JSON.parse(atob(token.split('.')[1]));
    return payload.exp ? payload.exp * 1000 : null;
  } catch {
    return null;
  }
}

function isTokenExpired(token) {
  const expiry = parseJwtExpiry(token);
  if (!expiry) return false; // If we can't parse, assume valid
  return Date.now() >= expiry;
}

async function getAuthToken() {
  const result = await tokenStorage.get(['detex_access_token']);
  const token = result.detex_access_token || null;
  if (token && isTokenExpired(token)) {
    await clearAuthToken();
    return null;
  }
  return token;
}

async function setAuthToken(token) {
  await tokenStorage.set({ detex_access_token: token });
}

async function clearAuthToken() {
  await tokenStorage.remove(['detex_access_token', 'detex_refresh_token']);
  // Also clear from local storage if using session storage
  if (chrome.storage.session) {
    await chrome.storage.local.remove(['detex_access_token', 'detex_refresh_token']);
  }
}

async function scanText(text) {
  const token = await getAuthToken();
  if (!token) {
    throw new Error('Not authenticated. Please log in.');
  }

  const response = await fetch(`${API_BASE}/api/v1/detection/text/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ text, language: 'auto' }),
  });

  if (response.status === 401) {
    throw new Error('Session expired. Please log in again.');
  }

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.error?.message || 'Scan failed');
  }

  const scan = await response.json();

  // Poll for result
  for (let i = 0; i < 30; i++) {
    await new Promise((r) => setTimeout(r, 1000));
    const resultResponse = await fetch(
      `${API_BASE}/api/v1/detection/scans/${scan.id}/result/`,
      {
        headers: { Authorization: `Bearer ${token}` },
      },
    );

    if (resultResponse.ok) {
      const result = await resultResponse.json();
      if (result.ai_percentage !== undefined) {
        return result;
      }
    }
  }

  throw new Error('Scan timed out');
}

// ═══════════════════════════════
// Message Handler
// ═══════════════════════════════

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === 'SCAN_TEXT') {
    scanText(message.text)
      .then((result) => sendResponse({ success: true, result }))
      .catch((error) => sendResponse({ success: false, error: error.message }));
    return true; // async response
  }

  if (message.type === 'LOGIN') {
    setAuthToken(message.token).then(() => sendResponse({ success: true }));
    return true;
  }

  if (message.type === 'LOGOUT') {
    clearAuthToken().then(() => sendResponse({ success: true }));
    return true;
  }

  if (message.type === 'GET_AUTH') {
    getAuthToken().then((token) => sendResponse({ token }));
    return true;
  }
});
