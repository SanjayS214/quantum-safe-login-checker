"""Scan the homepages of the most popular websites for post-quantum support.

Uses the Tranco list (the ranking of top sites that researchers use).

Usage:
    python3 scan_top.py            # top 200 sites
    python3 scan_top.py 50         # top 50 sites (good for a quick test)
Saves results to results_top.csv.
"""

import csv
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

from scan import scan_host

TRANCO_FILE = "top-1m.csv.zip"
OUTPUT_FILE = "results_top.csv"
WORKERS = 8  # how many sites to check at the same time
USER_AGENT = "QuantumSafeLoginChecker/0.1 (student research project, CU Boulder)"


def load_top_sites(n):
    """Read the first n domains from the Tranco zip file. Each line looks like '1,google.com'."""
    with zipfile.ZipFile(TRANCO_FILE) as z:
        with z.open(z.namelist()[0]) as f:
            sites = []
            for line in f:
                rank, domain = line.decode().strip().split(",")
                sites.append((int(rank), domain))
                if len(sites) == n:
                    return sites
    return sites


def find_landing_host(domain):
    """Visit https://domain and follow redirects to find the server people actually land on.

    Example: amazon.com redirects to www.amazon.com, so we return 'www.amazon.com'.
    Returns None if there is no working website (many Tranco entries are not websites,
    for example CDN or tracking domains).
    """
    request = urllib.request.Request(f"https://{domain}", headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            return urllib.parse.urlparse(response.geturl()).hostname
    except urllib.error.HTTPError as e:
        # The server answered (even with an error page like 403), so it is a real server.
        return urllib.parse.urlparse(e.url).hostname or domain
    except Exception:
        return None


def check_site(rank_and_domain):
    rank, domain = rank_and_domain
    landing = find_landing_host(domain)
    if landing is None:
        return {"rank": rank, "domain": domain, "landing_host": "",
                "status": "no website", "tls_version": "", "detail": "could not load homepage"}
    result = scan_host(landing)
    return {"rank": rank, "domain": domain, "landing_host": landing,
            "status": result["status"], "tls_version": result["tls_version"],
            "detail": result["detail"]}


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    sites = load_top_sites(n)
    print(f"Scanning the top {len(sites)} sites with {WORKERS} at a time...\n")

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        results = []
        for r in pool.map(check_site, sites):
            results.append(r)
            print(f"{r['rank']:>4}  {r['domain']:<28} {r['status']:<10} {r['landing_host']}")

    with open(OUTPUT_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    websites = [r for r in results if r["status"] in ("PQ", "not PQ")]
    pq = [r for r in websites if r["status"] == "PQ"]
    print(f"\n{len(websites)} of {len(results)} domains had a working website.")
    if websites:
        print(f"{len(pq)} of those {len(websites)} are post-quantum "
              f"({100 * len(pq) / len(websites):.0f}%).")
    print(f"Saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
