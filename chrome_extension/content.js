/**
 * Detex Chrome Extension — Content Script.
 *
 * Injected into web pages. Provides:
 * - Context menu scan integration
 * - Google Docs sidebar for real-time detection (future)
 */

// Listen for messages from background script
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === 'HIGHLIGHT_RESULT') {
    highlightText(message.result);
    sendResponse({ success: true });
  }
});

/**
 * Highlight selected text based on AI detection result.
 */
function highlightText(result) {
  const selection = window.getSelection();
  if (!selection || selection.rangeCount === 0) return;

  const range = selection.getRangeAt(0);
  const score = result.ai_percentage || 0;

  // Create highlight wrapper
  const wrapper = document.createElement('span');
  wrapper.className = 'detex-highlight';

  if (score > 70) {
    wrapper.style.backgroundColor = 'rgba(239, 68, 68, 0.15)';
    wrapper.title = `Detex: ${score}% AI Detected`;
  } else if (score > 40) {
    wrapper.style.backgroundColor = 'rgba(245, 158, 11, 0.15)';
    wrapper.title = `Detex: ${score}% Mixed Content`;
  } else {
    wrapper.style.backgroundColor = 'rgba(16, 185, 129, 0.15)';
    wrapper.title = `Detex: ${score}% Human`;
  }

  wrapper.style.borderRadius = '2px';
  wrapper.style.padding = '1px 2px';
  wrapper.style.cursor = 'help';

  try {
    range.surroundContents(wrapper);
  } catch (e) {
    // Complex selections may not be wrappable
    console.debug('Detex: Could not highlight selection', e);
  }
}
