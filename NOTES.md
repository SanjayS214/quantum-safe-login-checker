# Notes

## Day 2 (Dec 17, 2026): first hand tests

**Setup:** Ubuntu 26.04 on WSL, OpenSSL 3.5.5.

**Test command** (offers ONLY the post-quantum hybrid X25519MLKEM768):

```
openssl s_client -connect SITE:443 -servername SITE -groups X25519MLKEM768 -brief </dev/null
```

### Results

| Site | Result | TLS version | What I saw |
| --- | --- | --- | --- |
| cloudflare.com | PQ | 1.3 | `Negotiated TLS1.3 group: X25519MLKEM768` |
| google.com | PQ | 1.3 | `Negotiated TLS1.3 group: X25519MLKEM768` |
| chase.com | PQ | 1.3 | `Negotiated TLS1.3 group: X25519MLKEM768` |
| amazon.com | Not PQ | none | `handshake failure`, `SSL alert number 40` |
| colorado.edu | Not PQ | 1.2 | Connected, but with TLS 1.2 and no group line |

### What I learned

- **3 of 5 sites accepted the post-quantum hybrid.** Big tech and a big bank are already PQ.
- **amazon.com refused.** When we offered only the PQ option, its server hung up (`handshake failure`). Its server doesn't support PQ key exchange yet. (I tested `amazon.com`, not `www.amazon.com`. They might be different servers.)
- **colorado.edu is the surprise.** The connection *succeeded*, but only by falling back to the older TLS 1.2, which can't do post-quantum at all. The cipher `AES128-GCM-SHA256` also means it used plain RSA key exchange, an older method that doesn't even have "forward secrecy" (if the server's key ever leaks, past recorded traffic can be decrypted, no quantum computer needed). *(My interpretation; to double-check with a normal handshake.)*
- **Lesson for the scanner:** "connection established" does NOT mean PQ. The scanner must look for the `Negotiated TLS1.3 group: X25519MLKEM768` line.
- **Signatures are still classical everywhere.** `Signature type` showed ECDSA or RSA on every site. That's expected: post-quantum certificates aren't deployed on the web yet, and my project focuses on key exchange, the urgent part.

### Scanner run (scan.py)

`python3 scan.py cloudflare.com google.com chase.com amazon.com www.amazon.com colorado.edu` matched every hand test.

**New finding:** `amazon.com` is not PQ, but `www.amazon.com` IS PQ. They are different servers: `amazon.com` only redirects you to `www.amazon.com`, which is where you actually shop and log in. **Lesson:** the study must scan the server people actually land on, not just the bare domain name.

### Questions to follow up

- Where does the CU Boulder login page (not the homepage) send passwords?

## Day 4 (Dec 17, 2026): top 200 homepages

`python3 scan_top.py` on the Tranco top 200 (downloaded Dec 17, 2026). Full data in `results_top.csv`.

| Result | Count |
| --- | --- |
| Domains scanned | 200 |
| No working website (CDNs, DNS, tracking domains) | 62 |
| Errors (need a closer look) | 6 |
| Websites that answered PQ / not PQ | 132 |
| **Post-quantum** | **107 of 132 (81%)** |

### What I noticed

- **Most of the biggest sites are already PQ:** Google, YouTube, Facebook, Instagram, Apple, Microsoft, Amazon, PayPal, Reddit, ChatGPT, Wikipedia, TikTok, Zoom.
- **Some big names are not PQ yet:** **GitHub**, **Netflix**, ubuntu.com, nginx.org, ntp.org, and many Russian and Chinese sites (Yandex, VK, mail.ru, Baidu, QQ). Those regions often use different crypto standards or providers.
- **Sites using Cloudflare, Google or Akamai's networks are almost all PQ.** The provider in front of a site seems to decide more than the site itself. *(Hypothesis to check.)*
- **Microsoft login sites gave errors:** office.com, cloud.microsoft, live.com, outlook.com, skype.com (plus opera.com). These are exactly login sites, so they matter for the next step. Need to look at what OpenSSL printed.
- **Big caveat:** the top 200 is mostly giant tech companies with lots of engineers. 81% here doesn't mean 81% of the web. That's why the login-page step matters: even when the homepage is PQ, the login might not be.

## Day 5 (Dec 17, 2026): category scan, homepages of 179 hand-picked sites

`python3 scan_sites.py --list sites_by_category.csv`. Full data in `results_categories.csv`.

**Overall: 150 of 168 working websites are PQ (89%).**

| Category | PQ | Not PQ | No website / error | PQ rate |
| --- | --- | --- | --- | --- |
| Payments | 10 | 0 | 0 | 100% |
| Email & social | 14 | 0 | 1 | 100% |
| Banks | 23 | 1 | 2 | 96% |
| Shopping | 24 | 1 | 1 | 96% |
| Work & school | 17 | 1 | 1 | 94% |
| Health | 15 | 2 | 2 | 88% |
| Entertainment | 11 | 2 | 0 | 85% |
| Universities | 24 | 7 | 3 | 77% |
| Government | 12 | 4 | 1 | 75% |

### What I noticed

- **Money sites lead.** Banks, payment apps and shopping are 96-100% PQ. Only Citi (banks) and Temu (shopping) are not.
- **Universities and government lag** at about 75%.
- **CU Boulder is the only Colorado university that is NOT PQ.** CU Denver, UCCS, CSU, Mines, DU, UNC and MSU Denver all are. Others not PQ: MIT, Carnegie Mellon, U of Washington, Yale, UC San Diego, U of Utah.
- **Colorado.gov and Denver are not PQ, but the City of Boulder is.** Federal: VA and TreasuryDirect are not PQ. IRS, Login.gov and Student Aid are.
- **Health:** Cigna and GoodRx are not PQ.
- **Other big names not PQ:** Netflix, PlayStation, GitHub.
- **To fix:** 9 "no website" results (PNC, FirstBank, Humana, BCBS, Social Security, Best Buy, Illinois, Minnesota, NYU) are real websites. They probably blocked our Python request as a bot. The scanner needs a fallback that tests the server directly. 2 errors (Outlook, Microsoft 365) need a closer look.
- **This is homepages only.** Next: do the LOGIN pages tell the same story?

### Dec 17: added sites I personally care about

Added 22 sites: my UCHealth patient portal, CU Boulder Buff Portal and Canvas, more Colorado colleges, my old school (Peak to Peak Charter) and other K-12 sites (school districts, Infinite Campus, PowerSchool, College Board, Common App), class tools (Gradescope, Ed Discussion, Piazza), and utilities and phone companies (Xcel, Xfinity, Verizon, T-Mobile, AT&T, RTD). Discover and Capital One (my card) were already on the list. New total: 201 sites in 11 categories.

### Dec 17: rerun with 201 sites (11 categories)

**Overall: 164 of 187 working websites are PQ (88%).**

| Category | PQ | Not PQ | No website / error | PQ rate |
| --- | --- | --- | --- | --- |
| Payments | 10 | 0 | 0 | 100% |
| K-12 schools | 7 | 0 | 0 | 100% |
| Utilities & phone | 6 | 0 | 0 | 100% |
| Email & social | 14 | 0 | 1 | 100% |
| Banks | 23 | 1 | 2 | 96% |
| Shopping | 24 | 1 | 1 | 96% |
| Work & school tools | 18 | 2 | 2 | 90% |
| Health | 15 | 2 | 3 | 88% |
| Entertainment | 11 | 2 | 0 | 85% |
| Government | 12 | 4 | 1 | 75% |
| Universities | 24 | 11 | 4 | 69% |

**The biggest finding so far: CU Boulder's login server is not PQ.** Buff Portal and CU Canvas both redirect to `fedauth.colorado.edu`, CU's sign-in server, and it is NOT post-quantum. So every CU student's password goes over a connection that isn't quantum-safe. This is exactly the "follow the password" question, and we found it before even running the crawler.

- My old school **Peak to Peak is PQ**, and so are BVSD and St. Vrain. Every K-12 site I checked was PQ.
- Regis and Front Range Community College are not PQ. Neither is **Gradescope**, which CU uses for homework.
- My credit cards, Discover and Capital One, are PQ.
- To fix: the UCHealth patient portal and Colorado College showed "no website" (probably bot blocking or a different address). Piazza gave an error.

## Day 5 (Dec 17, 2026): 10,000-site homepage scan

`python3 scan_sites.py --top 10000` (Tranco list, Dec 17, 2026). It took about 20 minutes. Full data in `results_top10000.csv`.

| Result | Count |
| --- | --- |
| Post-quantum | 5,901 |
| Not PQ | 1,521 |
| No website (CDNs, DNS and tracking domains, or bot blocking) | 2,426 |
| Error | 152 |
| **PQ rate among working websites** | **5,901 of 7,422 (80%)** |

- That's about the same as the top 200 (81%), so PQ adoption doesn't drop much from the biggest sites down to #10,000.
- The top 10,000 includes many adult, gambling and piracy sites, since it ranks by traffic. Most use Cloudflare, which turns PQ on automatically.
- Next: compare by rank (top 100 vs. 1,000 vs. 10,000) and by country domain (.gov, .edu, .ru, .cn and so on).

## Day 6 (Dec 22, 2026): Follow the password (login pages)

`python3 find_login.py results_categories.csv` opened each website in a robot browser (Playwright), looked for a password box, and followed "Sign in" links up to 2 clicks. It found a sign-in form on **69 of 187** websites and recorded every server each sign-in page talked to (861 different servers in total). Then `python3 scan_login_hosts.py` ran the quantum-safe test on all of those servers and graded each site. Full data is in `login_pages.csv` and `login_results.csv`.

Grades: **A** = every server on the sign-in page is PQ. **B** = the servers that handle my password are PQ, but some other server on the page (ads, analytics, images) is not. **F** = a server that handles my password is NOT PQ.

| Grade | Sites |
| --- | --- |
| A | 26 |
| B | 37 |
| F | 6 |

**The 6 F sites** (password goes over a connection that is not quantum-safe):
- **UCHealth**: the homepage is PQ, but the patient portal login (`mychart.uchealth.org`) is not. This was the only site where the homepage looks safe but the password path isn't, and it protects health records.
- **Citi** (a big bank), **Veterans Affairs** (va.gov), **Netflix**, **GitHub**, and **Gradescope** (which CU uses for homework).

**The opposite also happens:** Cigna, Denver and PlayStation have homepages that are NOT PQ, but their login servers are PQ (grade B). So checking only the homepage gives the wrong answer both ways. That's why following the password matters.

**B is the most common grade (37 sites).** Almost every big site loads some outside servers (trackers, ad and image servers) that aren't PQ. Those don't see my password, but they do see what I'm doing on the page.

Password path PQ by category: payments, universities (only 2 found), shopping, email/social, K-12 and utilities 100%; banks 93%; entertainment 89%; government 86%; health 80%; work and school 75%.

**What the crawler missed (118 sites), and why:**
1. University and school homepages usually have no sign-in link. Students log in on a separate site (like CU's fedauth). These need the login address added by hand to `login_urls_manual.csv`.
2. Email-first logins (Experian, Verizon, Aetna, TikTok and others) ask for your email first and only show the password box after you click Next. The crawler only counts a password box, so it misses these.
3. Some sites blocked the robot browser (USAA, Fidelity, Anthem, studentaid.gov, Credit Karma).

Limitation: some sites send the password to a server through JavaScript only when you press Submit. The crawler never submits anything, so it can't always see that server.

## Day 7 (Dec 22, 2026, evening): hand check in a real browser

To make sure the scanner is right, I checked 10 servers by hand in Microsoft Edge (F12, then the Security tab, which shows the "Key exchange" for the connection). The scanner matched on 9 of 10:

| Site | What Edge showed | Scanner said | Match |
| --- | --- | --- | --- |
| github.com | TLS 1.3, X25519 | not PQ | yes |
| www.chase.com | X25519MLKEM768 | PQ | yes |
| www.citi.com | TLS 1.2, ECDHE_RSA with X25519 | not PQ | yes |
| accounts.google.com | X25519MLKEM768 | PQ | yes |
| www.uchealth.org (homepage) | X25519MLKEM768 | PQ | yes |
| mychart.uchealth.org (patient portal) | TLS 1.2, ECDHE_RSA with P-256 | not PQ | yes |
| www.gradescope.com | TLS 1.2, ECDHE_RSA with P-256 | not PQ | yes |
| www.netflix.com | TLS 1.3, X25519 | not PQ | yes |
| www.va.gov | TLS 1.2, ECDHE_RSA with P-256 | not PQ | yes |
| login.microsoftonline.com (CU Boulder login) | TLS 1.3, P-384 | PQ (St. Vrain, graded A) | **no** (see below) |

- The UCHealth finding holds up: the homepage uses quantum-safe key exchange, but the patient portal where you type your password uses old TLS 1.2 with P-256, which a future quantum computer could break.
- Citi and UCHealth MyChart are still on TLS 1.2, which can't do post-quantum key exchange at all.
- Something I noticed: Google and UCHealth's homepage used **QUIC** (HTTP/3, which runs over UDP). My scanner only tests the normal TCP connection. Here both gave the same answer, but it's a limitation to mention in the report.

**Big surprise: CU Boulder's login moved to Microsoft.** Going to canvas.colorado.edu now sends me to `login.microsoftonline.com` (Microsoft's sign-in server, with a CU Boulder page on it), not fedauth.colorado.edu. Edge showed **TLS 1.3 with P-384**, which is not quantum-safe. So my CU password still doesn't travel on a quantum-safe connection, just on a different server.

**This found a flaw in my scanner.** The crawler graded St. Vrain Valley Schools an A, and its login is also on login.microsoftonline.com. That's because my scanner only offers the quantum-safe option. When that's the only choice, Microsoft's server says yes. But a real browser offers several options, and Microsoft picks the old P-384 one. So my scanner measures "can this server do PQ?", not "does it actually use PQ with a normal browser?". I proved it with openssl. Offering only the PQ lock gave `Negotiated TLS1.3 group: X25519MLKEM768`. Offering the browser list (`-groups X25519MLKEM768:X25519:P-256:P-384`) gave `Peer Temp Key: ECDH, secp384r1, 384 bits` (P-384). **Fix:** scan.py version 2 now does the browser test first and records which lock the server picks. If that isn't PQ, it also runs the PQ-only test to see whether the server *could* do PQ (new column `pq_capable`).

## Day 7 (Dec 22, 2026): crawler v2 + browser-style scanner (v2)

Crawler v2 (login addresses found by hand in `login_urls_manual.csv`, waits for slow login boxes, tries a different link inside menus, looks like normal Chrome, retries without HTTP/2) found a sign-in form on **109 of 187** websites (was 69). Then `scan_login_hosts.py` tested 1,172 servers with scan.py v2, which offers the same locks a browser does and records which one the server picks.

| Grade | Sites |
| --- | --- |
| A (everything PQ) | 33 |
| B (password path PQ, some other server not) | 50 |
| F (a password server is not PQ) | 26 |

Password path PQ by category: payments, shopping, email/social and utilities 100%; banks 94%; entertainment 82%; work/school 80%; government 71%; health 67%; **K-12 33%; universities 29% (6 of 21)**.

**Universities are by far the worst.** 15 of 21 universities send your password over a connection that isn't quantum-safe. That includes CU Boulder (Buff Portal and Canvas), UCCS, Mines, DU, Harvard, Carnegie Mellon, UT Austin, UW, UCLA, Penn State, USC, UCSD and Utah. Many of them (CU Boulder, UCCS, Penn State, USC, and St. Vrain schools) use **Microsoft's login server**, which picks the older P-384 when a browser connects. The ones that got an A: UC Berkeley, Georgia Tech, Columbia, Purdue, Arizona State, Wisconsin.

**12 sites have a quantum-safe homepage but a password path that isn't:** UCHealth, UCCS, Mines, DU, Harvard, UT Austin, UCLA, Penn State, USC, Xbox (login.live.com, Microsoft again), St. Vrain and College Board. Looking only at the homepage would make all of these look safe.

Other F's: Citi, Cigna, VA, Denver, Netflix, GitHub and Gradescope.

Still missed (78 sites): bot blocking (USAA, Fidelity, Anthem, studentaid.gov, Credit Karma), email-first pages the crawler still doesn't recognize (Experian, Equifax, Medicare), and sites with no sign-in link found (many stores and hospitals).

**Microsoft's login server isn't consistent.** The "CAN do PQ but doesn't pick it" list printed 0, even though earlier by hand login.microsoftonline.com accepted the PQ-only offer. When I tested again, the server at 20.190.190.193 just cut the connection (`write:errno=104`, "connection reset") when offered only PQ. Microsoft runs many servers behind that one name, and it looks like only some of them can do PQ so far, maybe a rollout in progress. Either way, a normal browser gets P-384 (I saw this in Edge and in openssl), so the grade (not PQ) is right.

## Day 7 (Dec 22, 2026): homepage rescan with scan.py v2

`python3 scan_sites.py --list sites_by_category.csv`, now with the browser-style test, plus a direct openssl test for sites that block our simple web request. **Every one of the 201 sites now has a result** (before, 14 were "no website" or errors). **171 of 201 homepages are PQ (85%).**

| Category | PQ | not PQ | PQ rate |
| --- | --- | --- | --- |
| Payments | 10 | 0 | 100% |
| K-12 schools | 7 | 0 | 100% |
| Utilities | 6 | 0 | 100% |
| Shopping | 25 | 1 | 96% |
| Email and social | 14 | 1 | 93% |
| Banks | 24 | 2 | 92% |
| Health | 17 | 3 | 85% |
| Entertainment | 11 | 2 | 85% |
| Work and school | 18 | 4 | 82% |
| Government | 13 | 4 | 76% |
| Universities | 26 | 13 | 67% |

Not PQ: Citi, FirstBank (Colorado), Cigna, GoodRx, the UCHealth patient portal, VA, Treasury Direct, Colorado.gov, Denver, Temu, Outlook, Netflix, PlayStation, GitHub, Microsoft 365, Gradescope, Piazza, and 13 universities (CU Boulder and its Buff Portal and Canvas, MIT, Carnegie Mellon, Illinois, UW, Yale, UCSD, Utah, Colorado College, Regis, Front Range).

**K-12 vs. universities:** every K-12 homepage I checked is PQ, but **K-12 logins are only 1 of 3 and university logins only 6 of 21 (29%)**. Schools look fine from the outside, but the place where students type passwords usually isn't quantum-safe.

Regrading the login sites with the new homepage results: **A=33, B=51, F=25**. 11 sites have a PQ homepage but a password path that isn't. Xbox moved from F to B because login.live.com (Microsoft) gave PQ this time. That's another sign that Microsoft's servers don't all behave the same way.

## Day 7 (Dec 22, 2026): 10,000-site rescan with scan.py v2

`python3 scan_sites.py --top 10000` again, now with the browser-style test. Took about 25 minutes.

| Result | Version 1 (PQ-only offer) | Version 2 (browser offer) |
| --- | --- | --- |
| PQ | 5,901 | 5,917 |
| Not PQ | 1,521 | 1,657 |
| No website | 2,426 | 2,420 |
| Error | 152 | 6 |
| **PQ rate** | **80%** | **78%** |

- Errors dropped from 152 to 6. Many "errors" in version 1 were servers (like Microsoft's) that just hung up when offered only the PQ lock. Version 2 offers normal choices too, so they connect, and we can see they pick a non-PQ lock.
- The real-world PQ rate is **78%**, a bit lower than version 1 said. Version 2 is the honest number, because it's what a normal browser actually gets.

## Day 8 (Dec 23, 2026): charts and what I noticed

`python3 make_charts.py` makes 4 charts in `charts/`. My observations, for the report:

**Chart 1: homepage vs. password path**
- Payments are the most secure (100% on the homepage and 100% on the password path, 7 of 7). Utilities and phone are also 100% and 100%.
- Shopping and email/social have homepages that aren't all PQ (96%, 93%), but their password paths are 100%. They protect the part that matters most.
- **K-12 schools are the most surprising.** They're one of only three categories at 100% on the homepage, but only 1 of 3 password paths is PQ. Schools are supposed to be a safe place for students to log in.
- **Universities: 67% on the homepage vs. 29% on the password path.** A school account holds valuable information (grades, financial aid, personal details), and some accounts stay active after you graduate, so "harvest now, decrypt later" matters here.
- Banks are fine: 92% homepage, 94% password path.

**Chart 2: grades by category**
- Universities: 15 of 21 got an F. Only 2 got an A.
- K-12: 2 of 3 got an F.
- Banks: most got a B. The password is protected, but other servers on the login page (ads, analytics, images) aren't.
- Email and social are the strongest again.
- Payments are 100% on chart 1, but only 3 of 7 got an A. A protected password doesn't mean the whole page is protected. That's exactly what this study is about.

**Chart 3: top 10,000 by rank**
- 5,917 of 7,574 working websites are PQ (78%). The other 2,426 domains have no website (2,420) or gave an error (6), and 5,917 + 1,657 + 2,420 + 6 = 10,000.
- The rate goes down slightly as sites get less popular: 82% for the top 1,000, about 72-75% further down. Every group is at or above about 72%. The trend might continue past 10,000, but we didn't measure that.

**Chart 4: why sites aren't PQ**
- About two-thirds of the non-PQ sites already use TLS 1.3 and only need an update. About one-third are still on TLS 1.2 and need to upgrade first. So the switch is making good progress, but there's still work to do.

## Day 8 (Dec 23, 2026): extension vs. study

I loaded the extension (v0.3.3) in Firefox and opened sign-in pages from the study:

| Site | Study grade | Extension grade | Match |
| --- | --- | --- | --- |
| Citi | F | F | yes |
| Netflix | F | F | yes |
| Gradescope | F | F | yes |
| CU Canvas (login.microsoftonline.com) | F | F | yes |
| Wells Fargo | B | B | yes |
| Facebook | A | A | yes |
| Spotify | A | A | yes |
| Reddit | A | A (after fix) | yes. v0.3.3 found no box: Reddit builds its sign-in box inside "shadow DOM", which the extension couldn't see. Fixed in v0.3.4 |
| Amazon (after clicking "Hello, sign in") | B | B | yes |
| Xcel Energy (after clicking Sign In) | B | B | yes |

- **10 of 10 sign-in pages got the same grade in the extension as in the study.**
- Citi's page talked to **36** servers and Xcel's to **74**, including dozens of ad and tracking servers. Most people think they're visiting one website.

## Day 9 (Dec 26, 2026): wrap-up

- Extension v1.0.0 finished: 0 errors and 0 warnings in `web-ext lint`. Submitted to the Firefox Add-ons store.
- Wrote the full study report ([REPORT.md](REPORT.md)) and rewrote the README.
- Published GitHub release v1.0.0 with the extension zip.

**Final numbers:** 5,917 of 7,574 working top-10,000 websites quantum-safe (78%). 171 of 201 everyday homepages (85%). 109 sign-in pages graded across 1,172 servers: 33 A, 51 B, 25 F.

## Day 10 (Dec 29, 2026): extension approved

Mozilla approved version 1.0.0. It's live on the Firefox Add-ons store: https://addons.mozilla.org/en-US/firefox/addon/quantum-safe-login-checker/
