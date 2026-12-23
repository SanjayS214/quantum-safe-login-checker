"""Layer 3: is the PASSWORD's path quantum-safe, not just the homepage?

Reads login_pages.csv (made by find_login.py) and runs the PQ test from scan.py on:
  - the login page's server
  - the server of the frame that holds the login box (often a different server)
  - the server the login form sends your password to ("form action")
  - every other server the login page talked to (scripts, trackers, APIs)

Grades each site:
  A = every server is post-quantum
  B = the password's path is post-quantum, but some other servers on the page are not
  F = at least one server on the password's path is NOT post-quantum

Usage:  python3 scan_login_hosts.py
Saves:  login_results.csv
"""

import csv
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from scan import scan_host

INPUT_FILE = "login_pages.csv"
HOMEPAGE_FILE = "results_categories.csv"  # newest homepage results (from scan_sites.py --list)
OUTPUT_FILE = "login_results.csv"
WORKERS = 16


def main():
    with open(INPUT_FILE) as f:
        sites = [r for r in csv.DictReader(f) if r["found"] == "yes"]

    # Use the newest homepage result for each site (it may have been rescanned since the crawl).
    try:
        with open(HOMEPAGE_FILE) as f:
            newest = {r["domain"]: r["status"] for r in csv.DictReader(f)}
        for site in sites:
            site["homepage_status"] = newest.get(site["domain"], site["homepage_status"])
    except FileNotFoundError:
        pass

    # 1. Collect every server name we need to test, so each one is tested only once.
    all_hosts = set()
    for site in sites:
        all_hosts.update(h for h in site["hosts"].split(";") if h)
        for key in ("login_host", "form_frame_host", "form_action_host"):
            if site[key]:
                all_hosts.add(site[key])
    print(f"{len(sites)} sites with a login form. Testing {len(all_hosts)} different servers...\n")

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        scans = {r["host"]: r for r in pool.map(scan_host, sorted(all_hosts))}
    status = {h: r["status"] for h, r in scans.items()}

    # 2. Grade each site.
    results = []
    for site in sites:
        path = []  # servers your password touches, in order, without repeats
        for key in ("login_host", "form_frame_host", "form_action_host"):
            if site[key] and site[key] not in path:
                path.append(site[key])
        weak = [h for h in path if status.get(h) == "not PQ"]
        others = [h for h in site["hosts"].split(";") if h and h not in path]
        others_not_pq = [h for h in others if status.get(h) == "not PQ"]

        if weak:
            grade = "F"
        elif others_not_pq:
            grade = "B"
        else:
            grade = "A"

        results.append({
            "category": site["category"], "name": site["name"], "domain": site["domain"],
            "homepage_status": site["homepage_status"],
            "password_path": " > ".join(f"{h} ({status.get(h, '?')})" for h in path),
            "password_path_pq": "no" if weak else "yes",
            "weakest_link": weak[0] if weak else "",
            "other_servers": len(others),
            "other_servers_not_pq": len(others_not_pq),
            "not_pq_examples": ";".join(others_not_pq[:5]),
            "grade": grade,
        })

    with open(OUTPUT_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    # 3. Print a summary.
    print(f"{'Site':<34} {'Home':<7} {'Grade':<6} Weakest link")
    for r in results:
        print(f"{r['name'][:33]:<34} {r['homepage_status']:<7} {r['grade']:<6} {r['weakest_link']}")

    by_cat = defaultdict(lambda: [0, 0])
    for r in results:
        by_cat[r["category"]][0] += 1
        by_cat[r["category"]][1] += r["password_path_pq"] == "yes"
    print(f"\n{'Category':<15} {'sites':>5}  password path PQ")
    for cat, (n, ok) in sorted(by_cat.items(), key=lambda kv: -kv[1][1] / kv[1][0]):
        print(f"{cat:<15} {n:>5}  {ok} ({100 * ok / n:.0f}%)")

    surprise = [r for r in results if r["homepage_status"] == "PQ" and r["password_path_pq"] == "no"]
    print(f"\nHomepage is PQ but the password path is NOT: {len(surprise)} sites")
    for r in surprise:
        print(f"  {r['name']}: weakest link {r['weakest_link']}")
    # Servers on a password path that COULD do PQ but pick something older for real browsers.
    path_hosts = set()
    for site in sites:
        path_hosts.update(site[k] for k in ("login_host", "form_frame_host", "form_action_host") if site[k])
    capable = sorted(h for h in path_hosts if scans.get(h, {}).get("pq_capable") == "yes"
                     and status.get(h) == "not PQ")
    print(f"\nPassword servers that CAN do PQ but don't pick it for a browser: {len(capable)}")
    for h in capable:
        print(f"  {h}: {scans[h]['key_exchange']}")

    grades = defaultdict(int)
    for r in results:
        grades[r["grade"]] += 1
    print(f"\nGrades: A={grades['A']}  B={grades['B']}  F={grades['F']}. Saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
