<p align="center">
  <img src="extension/icons/icon-128.png" width="96" alt="Quantum-Safe Login Checker icon">
</p>

<h1 align="center">Quantum-Safe Login Checker</h1>

<p align="center">
  <b>Is your password quantum-safe? A safe homepage doesn't mean a safe sign-in.</b><br>
  A study of the top 10,000 domains, 201 everyday websites and 1,172 sign-in servers, plus a Firefox extension that grades any sign-in page A, B or F.
</p>

<p align="center">
  <a href="REPORT.md"><b>Read the full report</b></a> ·
  <a href="https://addons.mozilla.org/en-US/firefox/addon/quantum-safe-login-checker/"><b>Get the Firefox extension</b></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/study-complete-brightgreen" alt="Study: complete">
  <a href="https://addons.mozilla.org/en-US/firefox/addon/quantum-safe-login-checker/"><img src="https://img.shields.io/badge/Firefox_Add--ons-v1.0.0-FF7139?logo=firefoxbrowser&logoColor=white" alt="Firefox Add-ons v1.0.0"></a>
  <img src="https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white" alt="Python 3">
  <img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT License">
</p>

![Demo: UCHealth's homepage is quantum-safe, but its sign-in gets an F. Google's sign-in gets an A.](docs/demo.gif)

## The problem

Large quantum computers are expected to break the encryption that protects most web traffic today. Attackers don't have to wait for them: they can **record encrypted traffic now and decrypt it later**. In 2024, NIST published a quantum-safe replacement, **ML-KEM**, and many websites have already turned it on.

But most checks only test a site's **homepage**. When you log in, your password often goes to a *different* server: a separate sign-in page, your school's single sign-on, or a box loaded from another company. This project follows the password to find out whether **the whole path** is quantum-safe.

## What I found

| Result | Finding |
| --- | --- |
| **78%** | of working websites in the top 10,000 domains are quantum-safe on the homepage (5,917 of 7,574) |
| **11 sites** | have a quantum-safe homepage but a sign-in that isn't, including the UCHealth patient portal, Harvard, UCLA and College Board |
| **29%** | of university sign-in pages are quantum-safe (6 of 21), compared with 67% of university homepages. K-12: 1 of 3 sign-ins, despite 100% of homepages |
| **100%** | of payment, shopping and email/social sign-in pages are quantum-safe |
| **1 provider** | Microsoft's sign-in service, which picks a non-quantum-safe method for normal browsers, handles logins for CU Boulder, UCCS, Penn State, USC and St. Vrain Valley Schools |
| **33 A · 51 B · 25 F** | grades for the 109 sign-in pages the crawler found |

![Homepage vs. password path by category](charts/1_homepage_vs_password.png)

More charts, every F grade, and how I checked the results by hand are in the **[full report](REPORT.md)**.

## The Firefox extension

The extension brings the study to any page you visit:

- **Every page:** the toolbar badge shows **PQ** or **NOT**, and the popup lists every server the page talked to.
- **Sign-in pages:** it finds the password box, follows where your password goes, and grades the page:
  - **A:** every server on the page is quantum-safe.
  - **B:** your password's path is quantum-safe, but other servers on the page (ads, analytics) are not.
  - **F:** a server on your password's path is not quantum-safe. The popup names it.
- **Private:** it never reads what you type, and it collects and sends nothing.

| Grade F (UCHealth) | Grade B (Chase) | Grade A (Google) |
| --- | --- | --- |
| ![Grade F](docs/screenshot_f.png) | ![Grade B](docs/screenshot_b.png) | ![Grade A](docs/screenshot_a.png) |

**Install:** get it from the [Firefox Add-ons store](https://addons.mozilla.org/en-US/firefox/addon/quantum-safe-login-checker/) and click **Add to Firefox**. To use it in private windows, open `about:addons`, click the extension, and set **Run in Private Windows** to **Allow**.

To load your own copy instead (for example, after changing the code): download `qslc-1.0.0.zip` from the [latest release](https://github.com/SanjayS214/quantum-safe-login-checker/releases/latest), open `about:debugging` in Firefox, click **This Firefox**, then **Load Temporary Add-on**, and pick the zip file. A temporary add-on stays installed until you close Firefox.

It's Firefox-only because Firefox is the only browser that lets extensions see the key exchange of each connection (`webRequest.getSecurityInfo`).

## How it works

1. **Scanner** (`scan.py`, Python + OpenSSL 3.5): connects to a server, offers the same key exchanges a real browser offers, and records which one the server picks. If it picks `X25519MLKEM768`, the connection is quantum-safe.
2. **Homepage scans** (`scan_sites.py`): the top 10,000 domains from the [Tranco list](https://tranco-list.eu/), plus 201 hand-picked sites people trust with passwords, in 11 categories.
3. **Sign-in crawler** (`find_login.py`, Playwright): opens each site in a hidden browser, finds the sign-in page, and records every server the page talks to. It never types or submits anything.
4. **Grading** (`scan_login_hosts.py`): tests all 1,172 servers and grades each sign-in page A, B or F.
5. **Checking by hand:** 9 of 10 servers matched what Edge's DevTools showed. The 10th revealed a mistake in my first scanner, which I fixed before rerunning everything. 10 of 10 sign-in pages got the same grade in the extension.

## Run it yourself

Needs Ubuntu (or Windows with WSL), OpenSSL 3.5+, and Python 3.

```
git clone https://github.com/SanjayS214/quantum-safe-login-checker.git
cd quantum-safe-login-checker
python3 -m venv .venv && source .venv/bin/activate
pip install playwright matplotlib
playwright install --with-deps chromium
```

```
python3 scan_sites.py --list sites_by_category.csv   # homepages of the 201 sites
python3 find_login.py results_categories.csv         # find the sign-in pages
python3 scan_login_hosts.py                          # test every server and grade each page
python3 make_charts.py                               # make the charts
```

Step-by-step instructions, including the top-10,000 scan, are in [section 8 of the report](REPORT.md#8-how-to-reproduce).

## Limitations

Results are a snapshot from December 17-23, 2026. The crawler found sign-in pages on 109 of 201 sites (some sites block automated browsers), only regular TCP connections were scanned (not HTTP/3), and "not quantum-safe" means recorded traffic isn't protected against *future* quantum computers, not that a site is insecure today. Full details are in [section 5 of the report](REPORT.md#5-limitations).

## Repository

| Path | What it is |
| --- | --- |
| [`REPORT.md`](REPORT.md) | The full study: method, results, limitations, sources |
| [`NOTES.md`](NOTES.md) | My day-by-day research notes |
| `scan.py` | The quantum-safe test for one server |
| `scan_sites.py` | Homepage scans (top 10,000 or a list) |
| `scan_top.py` | My first top-200 scanner (kept for history; replaced by `scan_sites.py`) |
| `find_login.py` | The sign-in page crawler |
| `scan_login_hosts.py` | Tests every sign-in server and grades the pages |
| `summarize.py`, `make_charts.py` | Category totals and charts |
| `sites_by_category.csv`, `login_urls_manual.csv` | The 201 hand-picked sites and sign-in addresses found by hand |
| [`charts/`](charts) | The 4 charts in the report |
| [`docs/`](docs) | The demo GIF and screenshots for this page |
| `results_top10000.csv` | Homepage results for the top 10,000 domains |
| `results_categories.csv` | Homepage results for the 201 hand-picked sites |
| `login_pages.csv` | Sign-in pages the crawler found, and every server each one used |
| `login_results.csv` | The grade (A, B or F) for each of the 109 sign-in pages |
| `results_top.csv`, `results.csv` | Early test runs (top 200 and hand tests) from the first version of the scanner, kept for history |
| [`extension/`](extension) | The Firefox extension (Manifest V2, JavaScript) |

## Sources

- NIST, [FIPS 203: ML-KEM](https://csrc.nist.gov/pubs/fips/203/final) (2024)
- Veritasium, ["How Quantum Computers Break The Internet... Starting Now"](https://www.youtube.com/watch?v=-UrdExQW0cs)
- Computerphile, ["Post Quantum Cryptography"](https://www.youtube.com/watch?v=_MoRcYLN-7U)
- Le Pochat et al., [Tranco top sites ranking](https://tranco-list.eu/) (NDSS 2019)

All sources are listed in [the report](REPORT.md#sources).

## About

Built by **Sanjay Sudhakar**, Computer Science at the University of Colorado Boulder, in December 2026. The code was written with the help of [Claude Code](https://claude.com/claude-code). The idea, study design, site choices, hand checks and findings are my own.

Licensed under the [MIT License](LICENSE).
