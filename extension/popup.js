// Runs when you click the extension's icon. Asks the background script what it
// saw for this tab, then fills in the popup.

const GRADE_TEXT = {
  A: "Everything on this sign-in page uses quantum-safe encryption.",
  B: "Your password's path is quantum-safe, but some other servers on this page (ads, analytics, images) are not. They can't see your password, but they can see your visit.",
  "?": "Found a sign-in box, but not enough connection info yet. Reload the page (F5).",
};

function el(tag, className, text) {
  const e = document.createElement(tag);
  if (className) e.className = className;
  if (text !== undefined) e.textContent = text;
  return e;
}

function serverRow(host, s, role) {
  const li = el("li");
  const name = el("span", "host", host);
  if (role) {
    // On the password path, show what this server does, under its name.
    const box = el("span", "host");
    box.append(el("span", "", host), el("span", "role", role));
    return finishRow(li, box, s);
  }
  return finishRow(li, name, s);
}

function finishRow(li, name, s) {
  if (!s) {
    li.append(name, el("span", "tag wait", "Not yet"));
    return li;
  }
  li.title = `${s.tls}, ${s.kx}`;
  li.append(name, el("span", "kx", s.kx), el("span", "tag " + (s.pq ? "pq" : "notpq"), s.pq ? "PQ" : "Not PQ"));
  return li;
}

const KEY = [
  ["A", "#008a17", "Every server on this page is quantum-safe."],
  ["B", "#00876c", "Your password is safe, but other servers on the page aren't."],
  ["F", "#e0561b", "A server your password goes through isn't quantum-safe."],
];

// The grade key on sign-in pages: 3 rows, with this page's grade highlighted.
function showGradeKey(letter) {
  const key = document.getElementById("key");
  key.hidden = false;
  for (const [l, color, text] of KEY) {
    const li = el("li", l === letter ? "current" : "");
    const chip = el("span", "chip", l);
    chip.style.background = color;
    li.append(chip, el("span", "", text));
    key.append(li);
  }
}

async function main() {
  const [tab] = await browser.tabs.query({ active: true, currentWindow: true });
  const data = await browser.runtime.sendMessage({ type: "getTabData", tabId: tab.id });
  const summary = document.getElementById("summary");
  const pathList = document.getElementById("path");
  const list = document.getElementById("servers");

  if (!data || !data.servers[data.pageHost]) {
    summary.textContent = "No data yet. Reload the page (F5) with the extension on.";
    return;
  }

  const page = data.servers[data.pageHost];
  const grade = data.grade;
  let shownInPath = [];

  if (grade) {
    // A sign-in page: show the grade.
    summary.className = "grade-" + (grade.letter === "?" ? "unknown" : grade.letter);
    let explain = GRADE_TEXT[grade.letter];
    if (grade.letter === "F") {
      // Name the weak link: one non-quantum-safe server on the path is enough for an F.
      explain = `Your password goes through ${grade.weak.join(" and ")}, which is NOT quantum-safe. ` +
        "One weak link is enough: someone who records this connection today could decrypt it with a future quantum computer.";
    }
    summary.replaceChildren(el("span", "verdict", `Grade ${grade.letter}`), el("span", "", explain));
    document.getElementById("path-section").hidden = false;
    for (const h of grade.path) pathList.append(serverRow(h, data.servers[h], grade.roles[h]));
    shownInPath = grade.path;
    document.getElementById("servers-title").textContent = "Other servers on this page";
    showGradeKey(grade.letter);
  } else {
    // No sign-in box: just say whether the page itself is quantum-safe.
    summary.className = page.pq ? "pq" : "notpq";
    const detail = page.pq ? `${data.pageHost} uses ${page.kx}.` : `${data.pageHost} uses ${page.tls} with ${page.kx}.`;
    summary.replaceChildren(
      el("span", "verdict", page.pq ? "PQ: quantum-safe" : "Not PQ"),
      el("span", "", detail)
    );
    const tip = document.getElementById("tip");
    tip.hidden = false;
    tip.textContent = "Tip: on a sign-in page, this extension gives an A, B or F grade " +
      "for where your password goes, not just the page itself.";
  }

  // How many servers this page talked to. Most people think a page is just one website.
  const total = Object.keys(data.servers).length;
  if (total > 1) {
    const count = document.getElementById("count");
    count.hidden = false;
    count.append("This page quietly talked to ", el("b", "", String(total)), ` servers, not just ${data.pageHost}.`);
  }

  // Not-PQ servers first, so problems are at the top.
  const hosts = Object.keys(data.servers)
    .filter((h) => !shownInPath.includes(h))
    .sort((a, b) => data.servers[a].pq - data.servers[b].pq || a.localeCompare(b));
  for (const host of hosts) list.append(serverRow(host, data.servers[host]));
}

main();
