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
import sys
from urllib.parse import urljoin, urlparse

from playwright.sync_api import sync_playwright

OUTPUT_FILE = "login_pages.csv"
PAGE_TIMEOUT_MS = 20000

# JavaScript that runs INSIDE the web page. It finds the first visible link or
# button whose text looks like "Sign in" / "Log in" and returns its position.
FIND_SIGN_IN_LINK_JS = r"""
() => {
  const pattern = /\b(sign ?in|log ?in|login|sign on)\b/i;
  const elements = [...document.querySelectorAll('a, button')];
  for (let i = 0; i < elements.length; i++) {
    const el = elements[i];
    const text = (el.innerText || '') + ' ' + (el.getAttribute('aria-label') || '');
    const visible = el.offsetParent !== null;
    if (visible && pattern.test(text)) {
      return {index: i, href: el.href || null, text: text.trim().slice(0, 40)};
    }
  }
  return null;
}
"""

# JavaScript that looks at the sign-in page and describes its login form.
DESCRIBE_LOGIN_FORM_JS = r"""
() => {
  const password = document.querySelector('input[type=password]');
  const email = document.querySelector(
    'input[type=email], input[autocomplete=username], input[name*=user i], input[name*=email i], input[id*=email i]');
  const field = password || email;
  const form = field ? field.closest('form') : null;
  return {
    hasPassword: !!password,
    hasEmail: !!email,
    formAction: form && form.action ? form.action : null,
  };
}
"""


def load_websites(input_file, limit):
    with open(input_file) as f:
        rows = [r for r in csv.DictReader(f) if r["status"] in ("PQ", "not PQ")]
    return rows[:limit] if limit else rows


def host_of(url):
    return urlparse(url).hostname or ""


def check_site(browser, row):
    result = {
        "rank": row["rank"], "category": row.get("category", ""), "name": row.get("name", ""),
        "domain": row["domain"], "homepage_status": row["status"], "login_url": "", "login_host": "",
        "found": "no", "how": "", "password_field": "no", "email_field": "no",
        "form_action_host": "", "hosts": "",
    }
    context = browser.new_context()
    page = context.new_page()
    hosts = set()
    # Every time the page asks any server for anything, remember that server's name.
    page.on("request", lambda request: hosts.add(host_of(request.url)))

    try:
        page.goto(f"https://{row['landing_host']}", timeout=PAGE_TIMEOUT_MS,
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)  # give scripts 2 seconds to add buttons

        form = page.evaluate(DESCRIBE_LOGIN_FORM_JS)
        if form["hasPassword"]:
            result["how"] = "password box on homepage"
        else:
            link = page.evaluate(FIND_SIGN_IN_LINK_JS)
            if link is None:
                result["how"] = "no sign-in link found"
                return result
            result["how"] = f"followed '{link['text']}'"
            hosts.clear()  # only count servers contacted by the sign-in page itself
            if link["href"] and link["href"].startswith("http"):
                page.goto(link["href"], timeout=PAGE_TIMEOUT_MS, wait_until="domcontentloaded")
            else:
                page.locator("a, button").nth(link["index"]).click(timeout=5000)
            page.wait_for_timeout(3000)
            form = page.evaluate(DESCRIBE_LOGIN_FORM_JS)

        result["login_url"] = page.url
        result["login_host"] = host_of(page.url)
        result["password_field"] = "yes" if form["hasPassword"] else "no"
        result["email_field"] = "yes" if form["hasEmail"] else "no"
        if form["formAction"]:
            result["form_action_host"] = host_of(urljoin(page.url, form["formAction"]))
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

    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for row in sites:
            r = check_site(browser, row)
            results.append(r)
            print(f"{r['rank']:>4}  {(r['name'] or r['domain'])[:24]:<24} found={r['found']:<3} "
                  f"{r['login_host']:<28} {r['how']}")
        browser.close()

    with open(OUTPUT_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    found = sum(1 for r in results if r["found"] == "yes")
    print(f"\nFound a sign-in form on {found} of {len(results)} websites. Saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
