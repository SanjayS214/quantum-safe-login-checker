// Quantum-Safe Login Checker: content script (part 2).
//
// Firefox runs this file INSIDE every web page (and every frame inside a page).
// Its only job: look for a sign-in box and tell the background script
//   1. that this frame has a password (or email) box, and
//   2. which server the form would send your password to (the form's "action").
// It never reads what you type, and it never sends anything anywhere except
// to our own background script.

const LOGIN_WORDS = /sign.?in|log.?in|login|signon|auth/i;
let lastReport = "";

// Find elements, including ones hidden inside "shadow DOM": a private mini-page that
// some sites (like Reddit) build their sign-in boxes in. A normal search can't see
// inside it, so we open each shadow root and search there too.
function findAll(selector, root = document) {
  const found = [...root.querySelectorAll(selector)];
  for (const element of root.querySelectorAll("*")) {
    // openOrClosedShadowRoot is a Firefox feature that only extensions can use.
    const shadow = element.openOrClosedShadowRoot || element.shadowRoot;
    if (shadow) found.push(...findAll(selector, shadow));
  }
  return found;
}

function findLoginBoxes() {
  const passwords = findAll("input[type=password]");
  // Email-first logins (like Google): only an email box at first, password comes later.
  // We only count an email box if the page address looks like a sign-in page.
  const emails = LOGIN_WORDS.test(location.href)
    ? findAll("input[type=email], input[autocomplete=username]")
    : [];
  const boxes = passwords.length ? passwords : emails;
  if (!boxes.length) return;

  // Where would the form send the password? input.form.action is the full address
  // the browser would send to. No form (a JavaScript login) = we can't know yet.
  const actionHosts = new Set();
  for (const box of boxes) {
    if (box.form && box.form.action) {
      try { actionHosts.add(new URL(box.form.action).hostname); } catch (e) { /* bad address */ }
    }
  }

  const report = {
    type: "loginForm",
    hasPassword: passwords.length > 0,
    actionHosts: [...actionHosts],
  };
  // Only send when something changed, so we don't spam the background script.
  const key = JSON.stringify(report);
  if (key !== lastReport) {
    lastReport = key;
    browser.runtime.sendMessage(report);
  }
}

findLoginBoxes();

// Many sites add the login box a few seconds later (or after you click "Sign in"),
// so keep watching the page for changes for 30 seconds.
let timer = null;
const observer = new MutationObserver(() => {
  clearTimeout(timer);
  timer = setTimeout(findLoginBoxes, 500); // wait until the page stops changing for half a second
});
observer.observe(document.documentElement, { childList: true, subtree: true });
// Changes inside shadow DOM don't trigger the observer, so also check every 2 seconds.
const poll = setInterval(findLoginBoxes, 2000);
setTimeout(() => { observer.disconnect(); clearInterval(poll); }, 30000);
