"""Print the PQ rate for each category in results_categories.csv.

Usage: python3 summarize.py
"""

import csv
from collections import defaultdict

totals = defaultdict(lambda: {"PQ": 0, "not PQ": 0, "other": 0})
not_pq = defaultdict(list)

with open("results_categories.csv") as f:
    for row in csv.DictReader(f):
        bucket = row["status"] if row["status"] in ("PQ", "not PQ") else "other"
        totals[row["category"]][bucket] += 1
        if row["status"] == "not PQ":
            not_pq[row["category"]].append(row["name"])

print(f"{'Category':<15} {'PQ':>4} {'not PQ':>7} {'other':>6}   PQ rate")
for category, t in sorted(totals.items(), key=lambda kv: -kv[1]["PQ"] / max(1, kv[1]["PQ"] + kv[1]["not PQ"])):
    websites = t["PQ"] + t["not PQ"]
    rate = f"{100 * t['PQ'] / websites:.0f}%" if websites else "n/a"
    print(f"{category:<15} {t['PQ']:>4} {t['not PQ']:>7} {t['other']:>6}   {rate}")

print("\nNot PQ yet:")
for category, names in not_pq.items():
    print(f"  {category}: {', '.join(names)}")
