"""Quantum-Safe Login Checker: scanner.

Checks whether a website's server supports post-quantum key exchange
(the hybrid X25519MLKEM768) by running OpenSSL, the same way we did by hand.

Usage:
    python3 scan.py cloudflare.com google.com amazon.com
    python3 scan.py --file sites.txt
Results are printed and saved to results.csv.
"""

import csv
import subprocess
import sys
from datetime import datetime, timezone

PQ_GROUP = "X25519MLKEM768"
TIMEOUT_SECONDS = 10


def scan_host(host):
    """Return a dict describing whether `host` accepts post-quantum key exchange."""
    command = [
        "openssl", "s_client",
        "-connect", f"{host}:443",
        "-servername", host,
        "-groups", PQ_GROUP,   # offer ONLY the post-quantum hybrid
        "-brief",
    ]
    try:
        result = subprocess.run(
            command,
            stdin=subprocess.DEVNULL,  # same as "</dev/null": disconnect right away
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
        )
        output = result.stdout + result.stderr
    except subprocess.TimeoutExpired:
        return make_result(host, "error", "", "timed out")

    return parse_output(host, output)


def parse_output(host, output):
    """Turn OpenSSL's text output into a result. Kept separate so it is easy to test."""
    tls_version = ""
    for line in output.splitlines():
        if line.startswith("Protocol version:"):
            tls_version = line.split(":", 1)[1].strip()

    if f"Negotiated TLS1.3 group: {PQ_GROUP}" in output:
        return make_result(host, "PQ", tls_version, "accepted X25519MLKEM768")
    if "handshake failure" in output or "alert number 40" in output:
        return make_result(host, "not PQ", tls_version, "refused the PQ-only offer")
    if tls_version == "TLSv1.2":
        return make_result(host, "not PQ", tls_version, "fell back to TLS 1.2 (no PQ possible)")
    if "CONNECTION ESTABLISHED" in output:
        return make_result(host, "not PQ", tls_version, "connected without a PQ group")
    # Anything else: DNS failure, connection refused, etc.
    last_line = output.strip().splitlines()[-1] if output.strip() else "no output"
    return make_result(host, "error", tls_version, last_line[:120])


def make_result(host, status, tls_version, detail):
    return {
        "host": host,
        "status": status,
        "tls_version": tls_version,
        "detail": detail,
        "scanned_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def read_hosts(args):
    if args and args[0] == "--file":
        with open(args[1]) as f:
            return [line.strip() for line in f if line.strip() and not line.startswith("#")]
    return args


def main():
    hosts = read_hosts(sys.argv[1:])
    if not hosts:
        print(__doc__)
        return

    results = []
    for host in hosts:
        r = scan_host(host)
        results.append(r)
        print(f"{r['host']:<25} {r['status']:<7} {r['tls_version']:<8} {r['detail']}")

    with open("results.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    pq_count = sum(1 for r in results if r["status"] == "PQ")
    print(f"\n{pq_count} of {len(results)} sites are post-quantum. Saved to results.csv")


if __name__ == "__main__":
    main()
