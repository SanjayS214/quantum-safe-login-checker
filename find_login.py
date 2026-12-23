"""Crawler, part 1: find each site's sign-in page and record where a password would go.

For every website from results_top.csv, this script:
  1. Opens the homepage in a headless (invisible) Chrome browser.
  2. Looks for a "Sign in" / "Log in" link or button and follows it.
  3. On the sign-in page, records:
       - whether there is a password box (or an email box first, like Google's login)
       - the server the login form would send data to (the form's "action")
       - every server the page talked to while loading (scripts, APIs, trackers)

It NEVER types anything, logs in, or submits a form. It only loads pages.

Usage:
    python3 find_login.py results_categories.csv        # every website in that file
    python3 find_login.py results_categories.csv 10     # just the first 10 (good for testing)
Saves results to login_pages.csv.
"""

import csv
import re
import sys
from urllib.parse import urljoin, urlparse

from playwright.sync_api import sync_playwright

OUTPUT_FILE = "login_pages.csv"
# Optional: login page addresses found by hand, for sites the crawler can't figure out.
# Columns: domain,login_url   (example: americanexpress.com,https://www.americanexpress.com/en-us/account/login)
MANUAL_FILE = "login_urls_manual.csv"
PAGE_TIMEOUT_MS = 20000

# Words that mean "sign in" on a link or button.
SIGN_IN_WORDS = re.compile(r"\b(sign ?in|log ?in|login|sign on|log on|online banking|my account)\b", re.I)

# CSS selectors: "an input box of type password", and boxes that look like an email/username box.
PASSWORD_BOX = "input[type=password]"
EMAIL_BOX = ("input[type=email], input[autocomplete=username], input[autocomplete=email], "
             "input[name*=user i], input[id*=user i], input[name*=email i], input[id*=email i], "
             "input[name*=login i]")


def load_websites(input_file, limit):
    with open(input_file) as f:
        rows = [r for r in csv.DictReader(f) if r["status"] in ("PQ", "not PQ")]
    return rows[:limit] if limit else rows


def load_manual_urls():
    try:
        with open(MANUAL_FILE) as f:
            return {r["domain"]: r["login_url"] for r in csv.DictReader(f)}
    except FileNotFoundError:
        return {}


def host_of(url):
    return urlparse(url).hostname or ""


def describe_frame(frame):
    """Describe the login form in one frame, using Playwright "locators".

    Locators run in Playwright's own private copy of the page, so a website's
    scripts can't block them (American Express blocks scripts it didn't write).
    """
    password = frame.locator(PASSWORD_BOX)
    email = frame.locator(EMAIL_BOX)
    has_password = password.count() > 0
    has_email = email.count() > 0
    form_action = None
    box = password if has_password else (email if has_email else None)
    if box is not None:
        form = box.first.locator("xpath=ancestor::form[1]")
        if form.count() > 0:
            form_action = form.first.get_attribute("action", timeout=2000)
    return {"hasPassword": has_password, "hasEmail": has_email,
            "formAction": form_action, "frameUrl": frame.url}


def describe_all_frames(page):
    """Look for a login form in the page AND in every frame inside it.

    Many banks put their login box in an <iframe>, which is a small web page
    embedded inside the main page, often loaded from a different server.
    """
    best = {"hasPassword": False, "hasEmail": False, "formAction": None, "frameUrl": page.url}
    for frame in page.frames:
        try:
            form = describe_frame(frame)
        except Exception:
            continue  # some frames can't be read (still loading, blocked), skip them
        if form["hasPassword"] or (form["hasEmail"] and not best["hasEmail"]):
            best = form
            if form["hasPassword"]:
                break
    return best


def find_sign_in_link(page, skip_texts=()):
    """Return the first visible link or button whose text looks like 'Sign in', or None.

    skip_texts: link texts we already clicked on this same page, so the second
    click tries a NEW link (e.g. the "Log in" inside a menu) instead of the same one again.
    """
    candidates = page.locator("a, button").filter(has_text=SIGN_IN_WORDS)
    for i in range(min(candidates.count(), 15)):
        element = candidates.nth(i)
        try:
            if element.is_visible():
                text = " ".join(element.inner_text(timeout=1000).split())[:40]
                if text in skip_texts:
                    continue
                return element, element.get_attribute("href"), text
        except Exception:
            continue
    return None


def follow(page, context, element, href):
    """Go where a sign-in link points. Returns the page we end up on (it may be a new tab)."""
    pages_before = len(context.pages)
    full_href = urljoin(page.url, href) if href else None
    if full_href and full_href.startswith("http"):
        page.goto(full_href, timeout=PAGE_TIMEOUT_MS, wait_until="domcontentloaded")
    else:
        try:
            element.click(timeout=5000)
        except Exception:
            element.dispatch_event("click")  # something was covering it: click it directly
    page.wait_for_timeout(4000)
    if len(context.pages) > pages_before:  # the link opened a new tab or pop-up
        page = context.pages[-1]
        page.wait_for_timeout(3000)
    wait_for_login_box(page)
    return page


def wait_for_login_box(page):
    """Some sign-in pages draw the login box a few seconds late. Wait up to 6 more seconds for it."""
    try:
        page.wait_for_selector(f"{PASSWORD_BOX}, {EMAIL_BOX}", timeout=6000)
    except Exception:
        pass  # no box appeared; describe_all_frames will report that


def check_site(browser, row, manual_urls, user_agent):
    result = {
        "rank": row["rank"], "category": row.get("category", ""), "name": row.get("name", ""),
        "domain": row["domain"], "homepage_status": row["status"],
        "login_url": "", "login_host": "", "form_frame_host": "",
        "found": "no", "how": "", "password_field": "no", "email_field": "no",
        "form_action_host": "", "hosts": "",
    }
    # Pretend to be normal Chrome: "HeadlessChrome" in the browser's name gets us blocked by many sites.
    context = browser.new_context(user_agent=user_agent)
    page = context.new_page()
    hosts = set()
    # Every time any page in this browser asks any server for anything, remember the server.
    context.on("request", lambda request: hosts.add(host_of(request.url)))

    try:
        page.goto(f"https://{row['landing_host']}", timeout=PAGE_TIMEOUT_MS,
                  wait_until="domcontentloaded")
        page.wait_for_timeout(3000)  # give scripts time to add buttons and login boxes

        form = describe_all_frames(page)
        if row["domain"] in manual_urls:
            hosts.clear()
            page.goto(manual_urls[row["domain"]], timeout=PAGE_TIMEOUT_MS, wait_until="domcontentloaded")
            page.wait_for_timeout(4000)
            wait_for_login_box(page)
            form = describe_all_frames(page)
            result["how"] = "login address found by hand"
        elif form["hasPassword"]:
            result["how"] = "password box on homepage"
        else:
            # Up to 2 clicks: some sites have "My Account" -> menu -> "Sign in".
            steps = []
            tried = []
            for _ in range(2):
                url_before = page.url
                link = find_sign_in_link(page, tried)
                if link is None:
                    break
                element, href, text = link
                steps.append(f"'{text}'")
                hosts.clear()  # only count servers contacted by the sign-in page itself
                page = follow(page, context, element, href)
                # Same page still showing? Remember this text so the next click tries a different link.
                tried = tried + [text] if page.url == url_before else []
                form = describe_all_frames(page)
                if form["hasPassword"] or form["hasEmail"]:
                    break
            if not steps:
                result["how"] = "no sign-in link found"
                return result
            result["how"] = "followed " + " then ".join(steps)

        result["login_url"] = page.url
        result["login_host"] = host_of(page.url)
        result["form_frame_host"] = host_of(form["frameUrl"])
        result["password_field"] = "yes" if form["hasPassword"] else "no"
        result["email_field"] = "yes" if form["hasEmail"] else "no"
        if form["formAction"]:
            result["form_action_host"] = host_of(urljoin(form["frameUrl"], form["formAction"]))
        result["found"] = "yes" if (form["hasPassword"] or form["hasEmail"]) else "no"
    except Exception as e:
        result["how"] = f"error: {str(e).splitlines()[0][:80]}"
    finally:
        result["hosts"] = ";".join(sorted(h for h in hosts if h))
        context.close()
    return result


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else None
    sites = load_websites(sys.argv[1], limit)
    print(f"Looking for sign-in pages on {len(sites)} websites...\n")

    manual_urls = load_manual_urls()
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        # A second browser that only uses the older HTTP/1.1 protocol. Some sites (USAA, Fidelity)
        # reject the robot browser's HTTP/2 connection with ERR_HTTP2_PROTOCOL_ERROR.
        # This doesn't change the TLS (encryption) part we are testing.
        browser_http1 = p.chromium.launch(args=["--disable-http2"])
        blank = browser.new_page()
        user_agent = blank.evaluate("navigator.userAgent").replace("HeadlessChrome", "Chrome")
        blank.close()
        for row in sites:
            r = check_site(browser, row, manual_urls, user_agent)
            if "ERR_HTTP2" in r["how"]:
                r = check_site(browser_http1, row, manual_urls, user_agent)
                r["how"] += " (retried without HTTP/2)"
            results.append(r)
            print(f"{r['rank']:>4}  {(r['name'] or r['domain'])[:24]:<24} found={r['found']:<3} "
                  f"{r['login_host']:<28} {r['how']}")
        browser.close()
        browser_http1.close()

    with open(OUTPUT_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    found = sum(1 for r in results if r["found"] == "yes")
    print(f"\nFound a sign-in form on {found} of {len(results)} websites. Saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
