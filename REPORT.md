# Is Your Password Quantum-Safe? A safe homepage doesn't mean a safe sign-in

**Sanjay Sudhakar** · Computer Science, University of Colorado Boulder · December 2026

---

## Summary

Most checks of whether websites are quantum-safe only test the **homepage**. But when you log in, your password often goes somewhere else: a separate sign-in server, your school's single sign-on, or a box loaded from another company. So I asked: **is the password's whole path quantum-safe, or only the page you see?**

I built a scanner and a sign-in page crawler, then tested **10,000 popular domains**, **201 hand-picked websites** that people trust with their passwords, and **1,172 servers behind 109 sign-in pages**. I checked the results by hand in a real browser, then built a **Firefox extension** that grades any sign-in page A, B or F.

**Key findings**

1. **78% of popular websites are quantum-safe on the homepage** (5,917 of 7,574 working websites in the top 10,000).
2. **The homepage often gives the wrong answer.** 11 sites have a quantum-safe homepage but a password path that isn't, including the **UCHealth patient portal**, **Harvard**, **UCLA**, **UT Austin** and **College Board**.
3. **Schools are the weakest.** Every K-12 homepage I checked is quantum-safe, but only **1 of 3** K-12 sign-in pages is. For universities, **67%** of homepages are quantum-safe, but only **6 of 21 (29%)** sign-in pages are. My own school, CU Boulder, is one of the 15 that aren't.
4. **Sites that handle money lead the way.** Sign-in pages for payments, shopping and email/social are 100% quantum-safe; banks are at 94%.
5. **One provider can decide for many schools at once.** CU Boulder, UCCS, Penn State, USC and St. Vrain Valley Schools all log in through Microsoft's sign-in server, which picks an older, non-quantum-safe method for normal browsers.
6. **Checking by hand caught a mistake in my own scanner.** My first version was too generous. Fixing it lowered the numbers, but now they match what real browsers get.

![Homepage vs. password path](charts/1_homepage_vs_password.png)

## Why I did this

I first heard about post-quantum cryptography from family and friends, then watched Veritasium's video on how quantum computers could break the internet [1] and Computerphile's video on post-quantum cryptography [2]. I was surprised that so much of the web's security comes down to math problems like factoring huge numbers, and the idea of **"harvest now, decrypt later"** stuck with me: someone can record encrypted traffic today and decrypt it once quantum computers are big enough. I wanted to see how far real websites have come, and to go beyond homepages by following where the password actually goes. As a college student, I also wanted to test the sites I use myself. I expected schools and banks to be the best protected. That isn't what I found.

---

## 1. Background

**How HTTPS protects a password.** When your browser connects to a website, the two sides first agree on a secret key. This step is called the **key exchange**. Then they use that key to encrypt everything that follows, including your password. Today's key exchanges (X25519, P-256 and P-384) rely on math problems that Shor's algorithm, running on a large quantum computer, could solve quickly [1].

**Harvest now, decrypt later.** Someone who records an encrypted login today can store it and decrypt it years from now, once quantum computers are big enough. Passwords, health records and school records can stay valuable for years, and many people reuse their passwords. This is why the U.S. government plans to phase out the old methods between 2030 and 2035 [4].

**The fix.** In 2024, NIST published **ML-KEM** (FIPS 203), a quantum-safe key exchange [3]. Browsers and websites use it as a **hybrid** called `X25519MLKEM768` [5]. It combines both methods: X25519 is today's trusted math, and ML-KEM is new math designed to resist quantum computers. An attacker would have to break **both**, so the connection stays safe even if one of them turns out to have a weakness. Chrome, Edge and Firefox already offer it to every website. **The website's server decides whether to use it.**

**What this study checks.** Only the key exchange, because that's the part that protects recorded traffic. Every website also has a **certificate**, a digital ID card that proves it's really chase.com and not a fake. Those ID cards still use the old math on every website. That's a separate and less urgent problem: a fake ID only helps an attacker during a live attack, while recorded traffic can be decrypted years later.

---

## 2. Method

The study has four layers. All the code is in this repository.

| Layer | What | Tool |
| --- | --- | --- |
| 1. The big picture | Homepages of the top 10,000 domains on the Tranco list | `scan_sites.py --top 10000` |
| 2. Everyday sites | Homepages of 201 hand-picked sites in 11 categories, including Colorado banks, hospitals, schools and utilities | `scan_sites.py --list` |
| 3. Follow the password | Find each site's sign-in page, record every server it talks to, and grade it | `find_login.py`, `scan_login_hosts.py` |
| 4. Check by hand | Compare 10 servers in a real browser, and 10 sign-in pages in the extension | Edge DevTools, the extension |

**Why the Tranco list?** Rankings of the "most popular websites" disagree with each other, and some can be gamed. Tranco is a research ranking that combines several popular lists and averages them over 30 days, so it is harder to manipulate, and anyone who downloads the same version gets the same list [6]. It is widely used in security research, which makes my numbers comparable to other studies.

**The test.** For each server, my scanner uses OpenSSL 3.5 and offers the same list of key exchanges a real browser offers (`X25519MLKEM768, X25519, P-256, P-384`). The server picks one. If it picks ML-KEM, the server is **PQ** (quantum-safe).

**The sign-in crawler.** A crawler is a program that opens web pages and clicks around on its own, like a person would. Mine uses a hidden Chrome browser (Playwright). It opens each homepage and looks for a password box. If there isn't one, it follows "Sign in" or "Log in" links up to two clicks deep. For sites where the homepage has no sign-in link, like most universities, I found the sign-in address by hand. On each sign-in page, the crawler records:
- the server of the page itself,
- the server of any frame holding the sign-in box,
- the server the form sends the password to,
- and every other server the page loads (ads, analytics, images).

**It never types or submits anything.**

**Grades.**
- **A:** every server on the sign-in page is quantum-safe.
- **B:** every server on the password's path is quantum-safe, but other servers on the page are not. They never receive the password, but they can still see that you visited.
- **F:** at least one server on the password's path is not quantum-safe, so the password is exposed to harvest now, decrypt later.

**Why 201 hand-picked sites?** The top 10,000 is ranked by traffic, so it includes many background servers and sites people never log in to. I picked the accounts people actually trust with passwords: big banks and Colorado credit unions, hospitals and insurance, universities (every major Colorado school plus top national ones), government, shopping, email and social, school tools, and utilities. I also included sites I use myself, like CU Boulder's Buff Portal and Canvas, the UCHealth patient portal, and my old school district.

### A mistake I found in my own scanner

To start a secure connection, a browser sends a list of key exchanges it supports, and the server picks one. **My first scanner only offered ML-KEM**, so a server could either use it or refuse to connect.

While checking CU Boulder's login by hand in Edge, I saw Microsoft's sign-in server use **P-384**, the older method. But my scanner had marked it as PQ. So I tested the same server both ways:

```
Offer only ML-KEM:                 server uses X25519MLKEM768
Offer a normal browser's list:     server picks P-384
```

When ML-KEM is the only choice, Microsoft's server accepts it. When it gets the same choices a real browser offers, it **picks the older P-384**. So my first scanner was measuring "*can* this server use ML-KEM?" instead of "*does* it use ML-KEM for real users?" (Some of Microsoft's servers even refused to connect when offered only ML-KEM, which made the first results inconsistent.)

I rewrote the scanner to offer a browser's full list, and reran everything. The top-10,000 rate dropped from 80% to **78%**, and errors dropped from 152 to 6. The lower number is the accurate one.

---

## 3. Results

### 3.1 The top 10,000 domains

Of the top 10,000 Tranco domains, 2,420 have no website (they are background servers, like content delivery networks and ad servers) and 6 gave errors. That leaves **7,574 working websites, and 5,917 (78%) of them are quantum-safe.**

![Top 10,000 by rank](charts/3_top10000_by_rank.png)

Adoption drops slightly as sites get less popular: 82% for the top 1,000, and about 72-75% further down the list. Part of the reason is likely that large hosting companies (like Cloudflare, Google and Akamai) turned ML-KEM on for all their customers at once, so any site hosted with them got it automatically.

![Why not quantum-safe](charts/4_why_not_pq.png)

Of the sites that aren't quantum-safe, **about two-thirds already use TLS 1.3**, the current version of the protocol, so they could turn ML-KEM on with a software or settings update. **About one-third are still on TLS 1.2** (from 2008), which can't use quantum-safe key exchange at all. Those sites need a bigger upgrade first. Most of the web has already switched, but the remaining sites are the harder ones to fix.

### 3.2 Homepages vs. password paths

**171 of the 201 homepages (85%) are quantum-safe.** The crawler found a sign-in page on **109** of the 201 sites and tested the **1,172 different servers** those pages used.

| Category | Homepage PQ | Password path PQ | Sign-in pages graded |
| --- | --- | --- | --- |
| Payments | 100% | **100%** | 7 |
| Shopping | 96% | **100%** | 11 |
| Email & social | 93% | **100%** | 12 |
| Utilities & phone | 100% | **100%** | 3 |
| Banks | 92% | **94%** | 18 |
| Entertainment | 85% | **91%** | 11 |
| Work & school tools | 82% | **80%** | 10 |
| Government | 76% | **71%** | 7 |
| Health | 85% | **67%** | 6 |
| K-12 schools | 100% | **33%** | 3 |
| Universities | 67% | **29%** | 21 |

**Grades: 33 A, 51 B, 25 F.**

![Grades by category](charts/2_grades_by_category.png)

### 3.3 Where the homepage gives the wrong answer

If you only checked the homepage, these 11 sites would look safe. Their homepage is quantum-safe, but the password goes to a different server that isn't. The "weak link" is that server.

| Site | Weak link |
| --- | --- |
| UCHealth (patient portal) | mychart.uchealth.org |
| CU Colorado Springs | login.microsoftonline.com |
| Colorado School of Mines | my.mines.edu |
| University of Denver | login.du.edu |
| Harvard | login.harvard.edu |
| UT Austin | enterprise.login.utexas.edu |
| UCLA | shb.ais.ucla.edu |
| Penn State | login.microsoftonline.com |
| USC | login.microsoftonline.com |
| St. Vrain Valley Schools | login.microsoftonline.com |
| College Board | prod.idp.collegeboard.org |

**The opposite also happens.** PlayStation's homepage is not quantum-safe, but its sign-in server is (grade B). Checking only the homepage can be wrong in both directions.

**All 25 F grades:** Citi, UCHealth, Cigna, VA.gov, City of Denver, Netflix, GitHub, Gradescope, College Board, St. Vrain Valley Schools, and 15 university sign-in pages: CU Boulder (main site, Buff Portal and Canvas), UCCS, Mines, DU, Harvard, Carnegie Mellon, UT Austin, University of Washington, UCLA, Penn State, USC, UC San Diego and Utah.

### 3.4 What I noticed in each category

- **Payments** are the strongest: 100% on the homepage and 100% on the password path. But only 3 of 7 got an A, which shows that a protected password doesn't mean the whole page is protected.
- **Shopping and email/social** have a few homepages that aren't quantum-safe, but 100% of their password paths are. They protect the part that matters most.
- **Banks** are doing well: 92% of homepages and 94% of password paths. Most got a B because of ad and analytics servers on their sign-in pages. Citi was the only bank with an F; it still uses TLS 1.2.
- **Health:** UCHealth's homepage uses ML-KEM, but its patient portal, where you actually log in, uses TLS 1.2 with P-256. Health records stay sensitive for a lifetime, which makes them exactly the kind of data that harvest now, decrypt later puts at risk.
- **K-12 schools** were the biggest surprise. They're one of only three categories where every homepage is quantum-safe, but only 1 of 3 sign-in pages is. Schools are supposed to be a safe place for students to log in.
- **Universities** are the weakest: 67% of homepages but only 29% of password paths. As a student, my university account holds my grades, financial aid and personal details, and accounts like it often stay active after graduation. I was honestly surprised that CU Boulder, Colorado's flagship university, failed. I expected universities, along with banks, to have the strongest protection, because they hold so much sensitive data.

### 3.5 Why schools score so low

Most universities send students to a **single sign-on (SSO)** server, often run by an outside company. CU Boulder (Buff Portal and Canvas), UCCS, Penn State, USC and St. Vrain Valley Schools all log in through **Microsoft's sign-in server**, `login.microsoftonline.com`, which picks P-384 for normal browsers. That means one company's setting decides whether students at all of these schools, and likely many more that use the same service, are protected. The schools themselves may not know. Other universities run their own SSO servers (Harvard, UCLA, Mines and DU), and those were often on older settings even when the main website was quantum-safe.

### 3.6 Checking the results by hand

**In a real browser.** I opened 10 servers in Microsoft Edge (DevTools, Security tab, which shows the key exchange used). **9 of 10 matched my scanner.** The 10th, Microsoft's sign-in server, is how I found the mistake described in section 2.

| Server | Edge showed | Scanner |
| --- | --- | --- |
| github.com | TLS 1.3, X25519 | not PQ |
| www.chase.com | X25519MLKEM768 | PQ |
| www.citi.com | TLS 1.2, X25519 | not PQ |
| accounts.google.com | X25519MLKEM768 | PQ |
| www.uchealth.org | X25519MLKEM768 | PQ |
| mychart.uchealth.org | TLS 1.2, P-256 | not PQ |
| www.gradescope.com | TLS 1.2, P-256 | not PQ |
| www.netflix.com | TLS 1.3, X25519 | not PQ |
| www.va.gov | TLS 1.2, P-256 | not PQ |
| login.microsoftonline.com | TLS 1.3, P-384 | first version said PQ (wrong), fixed version says not PQ |

**In the extension.** I opened 10 sign-in pages from the study in Firefox with my extension. **All 10 got the same grade** as the study: Citi F, Netflix F, Gradescope F, CU Canvas F, Wells Fargo B, Amazon B, Xcel Energy B, Facebook A, Reddit A and Spotify A.

**Hidden servers.** The extension also counts how many servers each page talks to. Citi's sign-in page talked to **36** servers, and an Xcel Energy page talked to **74**, most of them ad and tracking companies. Most people think they're visiting just one website.

---

## 4. The Firefox extension

The **Quantum-Safe Login Checker** extension brings this study to any page you visit.

- **On every page:** the toolbar badge shows **PQ** or **NOT**, and the popup lists every server the page talked to, along with its key exchange.
- **On sign-in pages:** it finds the password box (including boxes inside frames and hidden "shadow DOM" sections), follows where the password goes, and gives the same **A / B / F** grade as the study. If the grade is F, it names the weak link.
- **Privacy:** it never reads what you type, and it collects and sends nothing.

It uses Firefox's `webRequest.getSecurityInfo()`, which reports the key exchange used by each real connection [7]. Chrome and Edge don't give extensions this information, which is why it's a Firefox extension.

I submitted it to the Firefox Add-ons store on December 26, 2026, and Mozilla approved it on December 29. It is available at [addons.mozilla.org](https://addons.mozilla.org/en-US/firefox/addon/quantum-safe-login-checker/).

---

## 5. Limitations

- **A snapshot in time.** All scans ran December 17-23, 2026. Websites change their settings, so these results will change too, hopefully for the better.
- **Many servers behind one name.** Big companies like Microsoft run many servers under one address, and they don't always have the same settings. Some of Microsoft's servers accepted ML-KEM and others refused. The grade reflects what a normal browser got during my test.
- **Only the classic connection type.** Browsers can reach a website in two ways. Most connections use **TCP**, the classic way, and that's what my scanner tests. Many big sites also support **HTTP/3**, a newer and faster way that runs over a different kind of connection called **QUIC**. A browser might use either one, and a site could set them up differently. In my hand checks, both gave the same answer, but I didn't test QUIC at scale.
- **The crawler missed some sign-in pages.** This is the biggest limitation. It found sign-in pages on 109 of 201 sites. It missed sites that block automated browsers (like USAA, Fidelity and Anthem), sites that ask for your email first on a separate page it didn't recognize, and sites with no visible sign-in link.
- **The submit step.** Some sites only decide where to send the password when you press "Sign in." The crawler never submits anything, so it can't always see that last server. The extension marks those servers as "Not yet" instead of guessing.
- **Small samples in some categories.** Only 3 K-12 and 6 health sign-in pages were graded, so one site changes those percentages a lot.
- **Key exchange only.** "Not quantum-safe" doesn't mean a site is insecure or hacked today. It means recorded traffic isn't protected against future quantum decryption.

## 6. Ethics

- **Public pages only.** Every page I tested is open to anyone. I never logged in, typed into a form or submitted anything, and I never used any real account.
- **Light traffic.** Each server got only a few normal connections, about the same as one person visiting. The homepage scanner identified itself as a CU Boulder student research project.
- **Honest about the crawler.** Some sites block anything that doesn't look like a normal browser, so the crawler used a normal browser identity. It still only loaded public pages, like any visitor.
- **No personal data.** I didn't collect anyone's information, and the extension collects nothing.
- **Settings, not vulnerabilities.** The results describe settings that anyone can check in their own browser. I'm not publishing any way to attack these sites, and none of them were "hacked."
- **Fair to the sites.** A non-quantum-safe result isn't a security failure today. The transition is still in progress, and many sites are probably already working on it.

## 7. What's next

- **Rerun the study every few months** to track how fast sites, and especially schools, switch over.
- **Test many more K-12 and health sites.** These were the most worrying results, and also the smallest samples. Testing more school districts and patient portals would show whether the pattern holds.
- **Find more sign-in pages.** With more time, I'd improve the crawler by recognizing email-first logins, collecting more sign-in addresses by hand, and following where the password goes on submit (using a test account on sites that allow one).
- **Test HTTP/3 (QUIC)** alongside regular connections.
- **Share the findings** with the IT security teams of affected schools and organizations, starting with CU Boulder, since one setting change at a sign-on provider could protect thousands of students.
- **Bring the extension to Chrome** if Chrome ever lets extensions see the key exchange.

## 8. How to reproduce

Anyone can check these results. You'll need Ubuntu (or Windows with WSL), **OpenSSL 3.5 or newer** (older versions don't support ML-KEM), and Python 3.

**1. Get the code and install the tools**
```
git clone https://github.com/SanjayS214/quantum-safe-login-checker.git
cd quantum-safe-login-checker
python3 -m venv .venv
source .venv/bin/activate
pip install playwright matplotlib
playwright install --with-deps chromium
openssl version          # should say 3.5 or newer
```

**2. Test one server** (to see the test for yourself)
```
openssl s_client -connect www.google.com:443 -groups X25519MLKEM768:X25519:P-256:P-384 -brief </dev/null
```
Look for `Negotiated TLS1.3 group: X25519MLKEM768` (quantum-safe) or another group name (not quantum-safe).

**3. Top 10,000 domains** (about an hour)
```
wget https://tranco-list.eu/top-1m.csv.zip
python3 scan_sites.py --top 10000        # saves results_top10000.csv
```
The Tranco list updates every day, so a newer download will have slightly different sites.

**4. The 201 hand-picked sites**
```
python3 scan_sites.py --list sites_by_category.csv   # saves results_categories.csv
python3 summarize.py                                 # PQ rate for each category
```

**5. Follow the password**
```
python3 find_login.py results_categories.csv   # finds sign-in pages, saves login_pages.csv (also uses login_urls_manual.csv)
python3 scan_login_hosts.py                    # tests every server and grades each page, saves login_results.csv
```
Tip: `python3 find_login.py results_categories.csv 10` runs just the first 10 sites as a quick test.

**6. Charts**
```
python3 make_charts.py    # saves 4 charts in charts/
```

**7. The extension.** Install it from the [Firefox Add-ons store](https://addons.mozilla.org/en-US/firefox/addon/quantum-safe-login-checker/), or load your own copy: in Firefox, go to `about:debugging`, choose "This Firefox", click "Load Temporary Add-on", and pick `extension/manifest.json` (or the `qslc-1.0.0.zip` file from the repository's Releases page).

Your numbers may differ a little from mine, since websites change their settings over time.

## Sources

1. Veritasium, ["How Quantum Computers Break The Internet... Starting Now"](https://www.youtube.com/watch?v=-UrdExQW0cs) (now titled "What makes quantum computers SO powerful?"), YouTube, 2023.
2. Computerphile, ["Post Quantum Cryptography"](https://www.youtube.com/watch?v=_MoRcYLN-7U), YouTube, 2026.
3. NIST, [FIPS 203: Module-Lattice-Based Key-Encapsulation Mechanism Standard (ML-KEM)](https://csrc.nist.gov/pubs/fips/203/final), August 2024.
4. NIST, [IR 8547: Transition to Post-Quantum Cryptography Standards](https://csrc.nist.gov/pubs/ir/8547/ipd) (draft), 2024.
5. IETF, [Post-quantum hybrid ECDHE-MLKEM Key Agreement for TLS 1.3](https://datatracker.ietf.org/doc/draft-ietf-tls-ecdhe-mlkem/) (defines X25519MLKEM768).
6. Le Pochat et al., ["Tranco: A Research-Oriented Top Sites Ranking Hardened Against Manipulation"](https://tranco-list.eu/), NDSS 2019.
7. MDN Web Docs, [webRequest.getSecurityInfo()](https://developer.mozilla.org/en-US/docs/Mozilla/Add-ons/WebExtensions/API/webRequest/getSecurityInfo).

## Acknowledgments

The code for this project was written with the help of **Claude Code**, Anthropic's AI coding assistant. The idea, the study design, the choice of sites, the hand checks and the observations in this report are my own.
