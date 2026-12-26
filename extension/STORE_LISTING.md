# Firefox add-ons store listing (copy into addons.mozilla.org when submitting)

**Name:** Quantum-Safe Login Checker

**Add-on URL:** quantum-safe-login-checker

**Summary (max 250 characters):**
See if the page you're on, and especially where your password goes, uses quantum-safe (post-quantum) encryption. Sign-in pages get an A, B or F grade.

**Description:**
Quantum computers may one day break the encryption that protects most of the web today. Attackers can record encrypted traffic now and decrypt it later ("harvest now, decrypt later"), so passwords sent today are already at risk.

This extension shows you, for real connections your browser makes, whether they use a quantum-safe key exchange (ML-KEM, the NIST standard from 2024).

On every page: the toolbar badge shows PQ (quantum-safe) or NOT, and the popup lists every server the page talked to, and how many there were.

On sign-in pages, it works differently: when the page has a password box, the extension follows your password and grades the page:
- A: every server on the page is quantum-safe.
- B: the servers that get your password are quantum-safe, but other servers on the page (ads, analytics, images) are not.
- F: a server on your password's path is NOT quantum-safe. The popup names the weak link.

Why this matters: in a study of 201 everyday websites, many homepages were quantum-safe while their sign-in servers were not (for example, every K-12 school homepage checked, but only 1 of 3 of their logins, and only 6 of 21 university logins).

Privacy: the extension never reads what you type, never collects data, and never sends anything anywhere. Everything stays in your browser.

Source code and the full study: https://github.com/SanjayS214/quantum-safe-login-checker

**Categories:** Privacy & Security

**Support website:** https://github.com/SanjayS214/quantum-safe-login-checker

**License:** MIT License

**Privacy policy:** not needed (no data leaves the device).

**Source code question ("Do you need to submit source code?"):** No. The code is plain, unminified JavaScript.

**Notes for reviewers:**
This extension reads the TLS key exchange group (webRequest.getSecurityInfo -> keaGroupName) of each response to show whether the connection used post-quantum ML-KEM.
- webRequest + webRequestBlocking + <all_urls>: getSecurityInfo can only be called from a blocking onHeadersReceived listener. The listener never modifies or cancels requests.
- tabs: to show per-tab results in the popup and badge.
- content.js only checks whether the page has a password/email input and reads the form's action URL. It never reads input values and sends nothing outside the extension.
No data is collected or transmitted. No remote code, no minification.
