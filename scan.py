"""Quantum-Safe Login Checker: scanner.

Checks whether a website's server USES post-quantum key exchange (the hybrid
X25519MLKEM768) when a normal browser connects, by running OpenSSL the way we did by hand.
Version 2 (Dec 22): offers the same list of locks a browser offers and records which one
the server picks. Version 1 offered ONLY the PQ lock, which made Microsoft's login server
look PQ even though it picks P-384 for real browsers.

Usage:
    python3 scan.py cloudflare.com google.com amazon.com
    python3 scan.py --file hosts.txt     # a text file with one host per line
Results are printed and saved to results.csv.
"""

import csv
import subprocess
import sys
from datetime import datetime, timezone

PQ_GROUP = "X25519MLKEM768"
# The locks a real browser (Chrome, Edge, Firefox) offers, best first. The SERVER picks one.
BROWSER_GROUPS = "X25519MLKEM768:X25519:P-256:P-384"
TIMEOUT_SECONDS = 10


def run_openssl(host, groups):
    command = [
        "openssl", "s_client",
        "-connect", f"{host}:443",
        "-servername", host,
        "-groups", groups,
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
        return result.stdout + result.stderr
    except subprocess.TimeoutExpired:
        return None


def scan_host(host):
    """Test `host` twice, like Day 7's hand test:

    1. Browser test: offer the same list of locks a browser does and see which one the
       server PICKS. This decides the status, because it's what really protects your password.
    2. Only if the server didn't pick PQ: offer ONLY the PQ lock, to see if it COULD do PQ.
       (Microsoft's login server can, but picks P-384 when it has a choice.)
    """
    output = run_openssl(host, BROWSER_GROUPS)
    if output is None:
        return make_result(host, "error", "", "timed out")
    result = parse_output(host, output)
    if result["status"] == "not PQ" and result["tls_version"] == "TLSv1.3":
        forced = run_openssl(host, PQ_GROUP)
        if forced and f"Negotiated TLS1.3 group: {PQ_GROUP}" in forced:
            result["pq_capable"] = "yes"
            result["detail"] += ", but CAN do PQ if it is the only choice"
    return result


def parse_output(host, output):
    """Turn OpenSSL's text output into a result. Kept separate so it is easy to test."""
    tls_version = ""
    key_exchange = ""
    for line in output.splitlines():
        line = line.strip()
        if line.startswith("Protocol version:"):
            tls_version = line.split(":", 1)[1].strip()
        elif line.startswith("Negotiated TLS1.3 group:"):
            key_exchange = line.split(":", 1)[1].strip()
        elif line.startswith(("Peer Temp Key:", "Server Temp Key:")) and not key_exchange:
            # e.g. "Peer Temp Key: ECDH, secp384r1, 384 bits" or "Peer Temp Key: X25519, 253 bits"
            parts = [p.strip() for p in line.split(":", 1)[1].split(",")]
            key_exchange = parts[1] if parts[0] == "ECDH" and len(parts) > 1 else parts[0]

    if "MLKEM" in key_exchange.upper():
        return make_result(host, "PQ", tls_version, f"picked {key_exchange}", key_exchange, "yes")
    if tls_version == "TLSv1.2":
        return make_result(host, "not PQ", tls_version,
                           f"TLS 1.2 with {key_exchange or 'classical key exchange'} (no PQ possible)",
                           key_exchange, "no")
    if "CONNECTION ESTABLISHED" in output or tls_version:
        return make_result(host, "not PQ", tls_version, f"picked {key_exchange or 'a classical group'}",
                           key_exchange, "no")
    if "handshake failure" in output or "alert number 40" in output:
        return make_result(host, "not PQ", tls_version, "handshake failed", "", "no")
    # Anything else: DNS failure, connection refused, etc.
    last_line = output.strip().splitlines()[-1] if output.strip() else "no output"
    return make_result(host, "error", tls_version, last_line[:120])


def make_result(host, status, tls_version, detail, key_exchange="", pq_capable=""):
    return {
        "host": host,
        "status": status,
        "tls_version": tls_version,
        "key_exchange": key_exchange,
        "pq_capable": pq_capable,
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
