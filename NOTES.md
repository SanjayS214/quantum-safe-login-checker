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

## Where to pick up next

1. Dec 26: improve coverage. Add university and school login addresses to `login_urls_manual.csv`, count email-first sign-in pages, retry blocked sites, fix the "no website" homepage results, and hand-check 10 sites.
2. Dec 27: charts.
3. Dec 28-31: Firefox extension.
4. At the end: move everything to the laptop (WSL, `gh repo clone`, re-download `top-1m.csv.zip`, venv and Playwright).
