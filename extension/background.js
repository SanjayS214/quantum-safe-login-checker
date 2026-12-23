// Quantum-Safe Login Checker: background script.
//
// Firefox runs this file in the background the whole time the extension is on.
// Every time a page (or anything on it: scripts, images, ads) gets an answer from a
// server, we ask Firefox: "which lock (key exchange) did that connection use?"
// That's the same question our openssl scanner asked, but now for the real
// connections YOUR browser makes.
//
// Part 2: content.js tells us when a page has a sign-in box. Then we grade the page:
//   A = every server on the page is quantum-safe (PQ)
//   B = the servers that get your password are PQ, but some other servers are not
//   F = a server that gets your password is NOT PQ

// What we know about each tab:
// { pageHost, servers: { hostname: {kx, tls, pq} }, login: null or {frameHosts, actionHosts, hasPassword} }
const tabData = {};

// Firefox calls ML-KEM hybrids names like "mlkem768x25519". Anything with ML-KEM
// (or its old name, Kyber) is post-quantum. Everything else (x25519, P-256...) is not.
function isPostQuantum(keyExchange) {
  return /mlkem|kyber/i.test(keyExchange || "");
}

function newTab(tabId, pageHost) {
  tabData[tabId] = { pageHost, servers: {}, login: null };
}

// Runs every time a server answers. "blocking" lets us call getSecurityInfo,
// which Firefox only allows inside this event.
browser.webRequest.onHeadersReceived.addListener(
  async (details) => {
    if (details.tabId < 0) return; // requests from Firefox itself, not from a tab
    const url = new URL(details.url);

    // A new page was opened in this tab: forget the old page's servers.
    if (details.type === "main_frame") newTab(details.tabId, url.hostname);
    if (!tabData[details.tabId]) newTab(details.tabId, "");
    const servers = tabData[details.tabId].servers;

    if (url.protocol !== "https:") {
      servers[url.hostname] = { kx: "not encrypted", tls: "none", pq: false };
    } else {
      const info = await browser.webRequest.getSecurityInfo(details.requestId, {});
      if (info.state === "secure" || info.state === "weak") {
        servers[url.hostname] = {
          kx: info.keaGroupName || "unknown",
          tls: info.protocolVersion || "unknown",
          pq: isPostQuantum(info.keaGroupName),
        };
      }
    }
    updateBadge(details.tabId);
  },
  { urls: ["<all_urls>"] },
  ["blocking"]
);

// content.js found a sign-in box in some frame of a tab.
browser.runtime.onMessage.addListener((message, sender) => {
  if (message.type === "getTabData") {
    const data = tabData[message.tabId] || null;
    return Promise.resolve(data && { ...data, grade: gradeTab(data) });
  }
  if (message.type === "loginForm" && sender.tab) {
    const data = tabData[sender.tab.id];
    if (!data) return;
    if (!data.login) data.login = { frameHosts: [], actionHosts: [], hasPassword: false };
    const login = data.login;
    const frameHost = new URL(sender.url).hostname; // the page or frame that holds the box
    if (!login.frameHosts.includes(frameHost)) login.frameHosts.push(frameHost);
    for (const h of message.actionHosts) if (!login.actionHosts.includes(h)) login.actionHosts.push(h);
    login.hasPassword = login.hasPassword || message.hasPassword;
    updateBadge(sender.tab.id);
  }
});

// The grade, the same rules as scan_login_hosts.py in our study.
function gradeTab(data) {
  if (!data || !data.login) return null;
  // The password path: the page, the frame holding the box, and where the form sends it.
  const path = [];
  const roles = {}; // host -> what it does for your password, shown in the popup
  const add = (h, role) => {
    if (!h) return;
    if (!path.includes(h)) path.push(h);
    roles[h] = roles[h] ? roles[h] + ", " + role : role;
  };
  add(data.pageHost, "the page you're on");
  for (const h of data.login.frameHosts) if (h !== data.pageHost) add(h, "holds the sign-in box");
  for (const h of data.login.actionHosts) add(h, "your password is sent here");
  const checked = path.filter((h) => data.servers[h]);
  const notYet = path.filter((h) => !data.servers[h]); // not contacted until you press Sign in
  const weak = checked.filter((h) => !data.servers[h].pq);
  const others = Object.keys(data.servers).filter((h) => !path.includes(h));
  const othersNotPQ = others.filter((h) => !data.servers[h].pq);

  let letter;
  if (!checked.length) letter = "?";
  else if (weak.length) letter = "F";
  else if (othersNotPQ.length) letter = "B";
  else letter = "A";
  return { letter, path, roles, notYet, weak, others, othersNotPQ };
}

const BADGE_COLORS = { A: "#008a17", B: "#00876c", F: "#e0561b", "?": "#666666" };

// The little label on the toolbar icon.
// On a sign-in page: the grade (A, B, F). On other pages: "PQ" or "NOT".
// (A badge only fits about 3-4 letters, so "Not PQ" is shortened to "NOT" there.)
function updateBadge(tabId) {
  const data = tabData[tabId];
  const page = data && data.servers[data.pageHost];
  const grade = gradeTab(data);
  let text = "";
  let color = "#666666";
  if (grade) {
    text = grade.letter;
    color = BADGE_COLORS[grade.letter];
  } else if (page) {
    text = page.pq ? "PQ" : "NOT";
    color = page.pq ? "#008a17" : "#e0561b";
  }
  browser.browserAction.setBadgeText({ tabId, text });
  browser.browserAction.setBadgeBackgroundColor({ tabId, color });
  browser.browserAction.setBadgeTextColor({ tabId, color: "#ffffff" });
}

// Firefox clears a tab's badge when the new page starts showing, which happens
// just AFTER we set it. So we set it again whenever the tab's loading status changes.
browser.tabs.onUpdated.addListener((tabId, changeInfo) => {
  if (changeInfo.status) updateBadge(tabId);
});

// Clean up when a tab is closed.
browser.tabs.onRemoved.addListener((tabId) => delete tabData[tabId]);
