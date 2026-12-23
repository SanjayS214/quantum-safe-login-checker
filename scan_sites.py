"""Scan many websites' homepages for post-quantum support.

Two modes:
    python3 scan_sites.py --top 200          # top N sites from the Tranco list
    python3 scan_sites.py --top 10000        # big context scan (about an hour)
    python3 scan_sites.py --list sites_by_category.csv   # hand-picked sites by category

Results are written one row at a time (so a crash or Ctrl+C keeps what was done):
    --top N   -> results_top{N}.csv
    --list F  -> results_categories.csv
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
WORKERS = 16  # how many sites to check at the same time (each site gets only a couple of connections)
USER_AGENT = "QuantumSafeLoginChecker/0.1 (student research project, CU Boulder)"
FIELDS = ["rank", "category", "name", "domain", "landing_host", "status", "tls_version", "detail"]


def load_top_sites(n):
    """First n domains from the Tranco zip. Each line looks like '1,google.com'."""
    sites = []
    with zipfile.ZipFile(TRANCO_FILE) as z:
        with z.open(z.namelist()[0]) as f:
            for line in f:
                rank, domain = line.decode().strip().split(",")
                sites.append({"rank": rank, "category": "", "name": "", "domain": domain})
                if len(sites) == n:
                    break
    return sites


def load_site_list(path):
    """Hand-picked list with columns category,name,domain."""
    with open(path) as f:
        return [{"rank": str(i), **row} for i, row in enumerate(csv.DictReader(f), start=1)]


def find_landing_host(domain):
    """Visit https://domain and follow redirects to the server people actually land on.

    Example: amazon.com redirects to www.amazon.com, so we return 'www.amazon.com'.
    Returns None if there is no working website.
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


# Only for the hand-picked list (--list): every site on it is a real website, so if our
# simple web request is blocked (some sites block anything that isn't a real browser),
# test www.domain and domain directly with openssl instead of giving up.
DIRECT_FALLBACK = False


def check_site(site):
    landing = find_landing_host(site["domain"])
    if landing is None and DIRECT_FALLBACK:
        for host in (f"www.{site['domain']}", site["domain"]):
            result = scan_host(host)
            if result["status"] != "error":
                return {**site, "landing_host": host, "status": result["status"],
                        "tls_version": result["tls_version"],
                        "detail": result["detail"] + " (homepage blocked our request; tested the server directly)"}
    if landing is None:
        return {**site, "landing_host": "", "status": "no website", "tls_version": "",
                "detail": "could not load homepage"}
    result = scan_host(landing)
    return {**site, "landing_host": landing, "status": result["status"],
            "tls_version": result["tls_version"], "detail": result["detail"]}


def main():
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "--top":
        sites = load_top_sites(int(args[1]))
        output_file = f"results_top{args[1]}.csv"
    elif len(args) == 2 and args[0] == "--list":
        sites = load_site_list(args[1])
        output_file = "results_categories.csv"
        global DIRECT_FALLBACK
        DIRECT_FALLBACK = True
    else:
        print(__doc__)
        return

    print(f"Scanning {len(sites)} sites, {WORKERS} at a time. Saving to {output_file}\n")
    counts = {}
    with open(output_file, "w", newline="") as f, ThreadPoolExecutor(max_workers=WORKERS) as pool:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for i, r in enumerate(pool.map(check_site, sites), start=1):
            writer.writerow(r)
            f.flush()  # save to disk right away
            counts[r["status"]] = counts.get(r["status"], 0) + 1
            label = r["name"] or r["domain"]
            print(f"{i:>5}/{len(sites)}  {label:<34} {r['status']:<10} {r['landing_host']}")

    websites = counts.get("PQ", 0) + counts.get("not PQ", 0)
    print(f"\nSummary: {counts}")
    if websites:
        print(f"{counts.get('PQ', 0)} of {websites} websites are post-quantum "
              f"({100 * counts.get('PQ', 0) / websites:.0f}%).")


if __name__ == "__main__":
    main()
