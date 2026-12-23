# Firefox add-ons store listing (copy into addons.mozilla.org when submitting)

**Name:** Quantum-Safe Login Checker

**Summary (short, max 250 characters):**
See if the page you're on, and especially where your password goes, uses quantum-safe (post-quantum) encryption. Sign-in pages get an A, B or F grade.

**Description:**
Quantum computers may one day break the encryption that protects most of the web today. Attackers can record encrypted traffic now and decrypt it later ("harvest now, decrypt later"), so passwords sent today are already at risk.

This extension shows you, for real connections your browser makes, whether they use a quantum-safe key exchange (ML-KEM, the NIST standard from 2024).

**On every page:** the toolbar badge shows PQ (quantum-safe) or NOT, and the popup lists every server the page talked to.

**On sign-in pages, it works differently:** when the page has a password box, the extension follows your password and grades the page:
- A: every server on the page is quantum-safe.
- B: the servers that get your password are quantum-safe, but other servers on the page (ads, analytics, images) are not.
- F: a server on your password's path is NOT quantum-safe. The popup names the weak link.

Why this matters: in a study of 201 everyday websites, many homepages were quantum-safe while their sign-in servers were not (for example, 100% of K-12 school homepages, but only 1 of 3 of their logins).

**Privacy:** The extension never reads what you type, never collects data, and never sends anything anywhere. Everything stays in your browser.

Source code and the full study: https://github.com/SanjayS214/quantum-safe-login-checker
