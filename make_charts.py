"""Make the study's charts as PNG pictures in the charts/ folder.

Reads the result files the other scripts made:
    results_categories.csv   (scan_sites.py --list)   homepages of the 201 hand-picked sites
    login_results.csv        (scan_login_hosts.py)     A/B/F grades of the sign-in pages
    results_top10000.csv     (scan_sites.py --top 10000)

Usage:  python3 make_charts.py
Makes:  charts/1_homepage_vs_password.png
        charts/2_grades_by_category.png
        charts/3_top10000_by_rank.png
        charts/4_why_not_pq.png
"""

import csv
import os
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")  # draw straight to files; we don't need a window
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

OUT = "charts"

# Colors (a colorblind-safe set). Each color has one job everywhere:
BLUE = "#257de0"     # homepage / PQ
ORANGE = "#f47230"   # password path
AQUA = "#00b894"     # grade B
TEXT = "#191919"
MUTED = "#666666"
GRID = "#e6e6e6"

NICE = {
    "bank": "Banks", "payments": "Payments", "health": "Health", "university": "Universities",
    "government": "Government", "shopping": "Shopping", "email_social": "Email & social",
    "entertainment": "Entertainment", "work_school": "Work & school tools",
    "k12_school": "K-12 schools", "utilities": "Utilities & phone",
}

plt.rcParams.update({
    "font.size": 11, "axes.edgecolor": GRID, "axes.labelcolor": TEXT,
    "xtick.color": TEXT, "ytick.color": TEXT, "axes.spines.top": False,
    "axes.spines.right": False, "figure.dpi": 150,
})


def read(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def style(ax, title, subtitle):
    ax.set_title(title, loc="left", fontsize=14, fontweight="bold", color=TEXT, pad=26)
    ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=10, color=MUTED)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def footnote(fig, text):
    """Small note under the chart (like an asterisk note in a paper)."""
    fig.text(0.01, 0.01, text, fontsize=8.5, color=MUTED, ha="left", va="bottom", wrap=True)


def save(fig, name, bottom=None):
    fig.tight_layout()
    if bottom:
        fig.subplots_adjust(bottom=bottom)  # leave room for the footnote
    path = os.path.join(OUT, name)
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    print("made", path)


def chart_homepage_vs_password(homes, logins):
    """THE main chart: for each category, % of homepages that are PQ vs. % of password paths."""
    home = defaultdict(lambda: [0, 0])  # category -> [PQ count, websites]
    for r in homes:
        if r["status"] in ("PQ", "not PQ"):
            home[r["category"]][1] += 1
            home[r["category"]][0] += r["status"] == "PQ"
    pw = defaultdict(lambda: [0, 0])
    for r in logins:
        pw[r["category"]][1] += 1
        pw[r["category"]][0] += r["password_path_pq"] == "yes"

    cats = [c for c in pw if home[c][1]]
    cats.sort(key=lambda c: -pw[c][0] / pw[c][1])  # best first, so the worst ends up at the bottom
    home_pct = [100 * home[c][0] / home[c][1] for c in cats]
    pw_pct = [100 * pw[c][0] / pw[c][1] for c in cats]

    fig, ax = plt.subplots(figsize=(9, 6.5))
    y = range(len(cats))
    h = 0.36
    ax.barh([i - h / 2 - 0.01 for i in y], home_pct, height=h, color=BLUE, label="Homepage")
    ax.barh([i + h / 2 + 0.01 for i in y], pw_pct, height=h, color=ORANGE, label="Password path")
    for i, c in enumerate(cats):
        ax.text(home_pct[i] + 1, i - h / 2, f"{home_pct[i]:.0f}%", va="center", fontsize=9, color=MUTED)
        ax.text(pw_pct[i] + 1, i + h / 2, f"{pw_pct[i]:.0f}%  ({pw[c][0]} of {pw[c][1]})",
                va="center", fontsize=9, color=TEXT)
    ax.set_yticks(list(y), [NICE.get(c, c) for c in cats])
    ax.invert_yaxis()
    ax.set_xlim(0, 118)
    ax.set_xticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
    style(ax, "Homepage vs. password path: which one is quantum-safe?",
          "% of sites in each category that are quantum-safe, on the homepage and where your password goes")
    ax.legend(loc="lower right", frameon=False)
    save(fig, "1_homepage_vs_password.png")


def chart_grades(logins):
    """Stacked bars: how many sites in each category got A, B or F."""
    counts = defaultdict(lambda: {"A": 0, "B": 0, "F": 0})
    for r in logins:
        counts[r["category"]][r["grade"]] += 1
    cats = sorted(counts, key=lambda c: counts[c]["F"] / sum(counts[c].values()))
    cats.reverse()

    fig, ax = plt.subplots(figsize=(9, 6))
    left = [0] * len(cats)
    colors = {"A": BLUE, "B": AQUA, "F": ORANGE}
    labels = {"A": "A: everything PQ", "B": "B: password PQ, other servers not", "F": "F: password path not PQ"}
    for g in ("A", "B", "F"):
        vals = [counts[c][g] for c in cats]
        ax.barh(range(len(cats)), vals, left=left, color=colors[g], label=labels[g],
                edgecolor="white", linewidth=2, height=0.6)  # white edge = 2px gap between segments
        for i, v in enumerate(vals):
            if v >= 2:
                ax.text(left[i] + v / 2, i, str(v), ha="center", va="center", fontsize=9, color="white",
                        fontweight="bold")
        left = [a + b for a, b in zip(left, vals)]
    ax.set_yticks(range(len(cats)), [NICE.get(c, c) for c in cats])
    ax.invert_yaxis()
    total = {g: sum(counts[c][g] for c in cats) for g in "ABF"}
    style(ax, f"How {len(logins)} sign-in pages scored, by category",
          f"{total['A']} got an A, {total['B']} got a B, and {total['F']} got an F")
    ax.set_xlabel("Number of sites")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))  # whole numbers only: no "2.5 sites"
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    footnote(fig, "Sites: 201 hand-picked accounts people use every day, including Colorado ones. "
                  "A sign-in page was found on 109 of them.\n"
                  "B means the password itself is protected, but other servers on the page (ads, analytics, images) "
                  "are not, so they can see you visited, not your password.")
    save(fig, "2_grades_by_category.png", bottom=0.17)


def chart_top10000(top):
    """PQ rate for each group of 1,000 sites in the Tranco top 10,000."""
    buckets = defaultdict(lambda: [0, 0])
    for r in top:
        if r["status"] in ("PQ", "not PQ"):
            b = (int(r["rank"]) - 1) // 1000
            buckets[b][1] += 1
            buckets[b][0] += r["status"] == "PQ"
    keys = sorted(buckets)
    pct = [100 * buckets[k][0] / buckets[k][1] for k in keys]
    names = [f"{k * 1000 + 1:,}-\n{(k + 1) * 1000:,}" for k in keys]
    pq = sum(buckets[k][0] for k in keys)
    sites = sum(buckets[k][1] for k in keys)

    fig, ax = plt.subplots(figsize=(10, 5.6))
    # Shade each bar by its value: darker blue = more quantum-safe.
    shades = plt.cm.Blues([0.45 + 0.5 * (p - min(pct)) / max(1, max(pct) - min(pct)) for p in pct])
    ax.bar(range(len(keys)), pct, color=shades, width=0.7)
    overall = 100 * sum(buckets[k][0] for k in keys) / sum(buckets[k][1] for k in keys)
    ax.axhline(overall, color=ORANGE, linewidth=2, linestyle="--")
    ax.set_xlim(-0.6, len(keys) + 0.6)  # extra room on the right for the "average" label
    ax.text(len(keys) - 0.45, overall + 1.5, f"average\n{overall:.0f}%", color=ORANGE, ha="left", va="bottom",
            fontsize=9, fontweight="bold")
    for i, p in enumerate(pct):
        ax.text(i, 4, f"{p:.0f}%", ha="center", fontsize=10, color="white", fontweight="bold")
    ax.set_xticks(range(len(keys)), names, fontsize=8)
    ax.set_ylim(0, 100)
    ax.set_yticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    ax.set_title("Quantum-safe homepages across the 10,000 most popular domains", loc="left",
                 fontsize=14, fontweight="bold", color=TEXT, pad=26)
    ax.text(0, 1.02, f"{pq:,} of {sites:,} working websites are quantum-safe ({100 * pq / sites:.0f}%), by popularity rank",
            transform=ax.transAxes, fontsize=10, color=MUTED)
    ax.set_xlabel("Popularity rank (Tranco list)")
    total = len(top)
    no_site = sum(1 for r in top if r["status"] == "no website")
    errors = sum(1 for r in top if r["status"] == "error")
    footnote(fig, f"* Tranco is a ranking of the most-visited domains made by researchers, so studies can compare results. "
                  f"Of the top {total:,} domains, {no_site:,} have no website\n(background servers like CDNs, "
                  f"ad and tracking servers) and {errors} gave errors, which leaves {sites:,} working websites.")
    save(fig, "3_top10000_by_rank.png", bottom=0.2)


def chart_why_not(top):
    """Of the sites that are NOT PQ: how many are stuck on old TLS 1.2 vs. TLS 1.3 without PQ."""
    old = sum(1 for r in top if r["status"] == "not PQ" and r["tls_version"] == "TLSv1.2")
    new = sum(1 for r in top if r["status"] == "not PQ" and r["tls_version"] == "TLSv1.3")
    labels = ["TLS 1.3, but picked a\nclassical lock (easy fix)", "Still on TLS 1.2\n(must upgrade first)"]
    vals = [new, old]

    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.barh([0, 1], vals, color=[AQUA, ORANGE], height=0.55)
    for i, v in enumerate(vals):
        ax.text(v + max(vals) * 0.01, i, f"{v:,}  ({100 * v / (old + new):.0f}%)", va="center", fontsize=10)
    ax.set_xlabel("Number of websites")
    ax.set_yticks([0, 1], labels)
    ax.invert_yaxis()
    ax.set_xlim(0, max(vals) * 1.25)
    style(ax, "Why aren't the other sites quantum-safe?",
          f"The {old + new:,} not-quantum-safe websites in the top 10,000")
    footnote(fig, "TLS is the system that encrypts a connection. TLS 1.3 sites only need a settings or software update "
                  "to turn on quantum-safe key exchange.\nTLS 1.2 (from 2008) can't do it at all, "
                  "so those sites have to upgrade to TLS 1.3 first.")
    save(fig, "4_why_not_pq.png", bottom=0.27)


def main():
    os.makedirs(OUT, exist_ok=True)
    homes = read("results_categories.csv")
    logins = read("login_results.csv")
    top = read("results_top10000.csv")
    chart_homepage_vs_password(homes, logins)
    chart_grades(logins)
    chart_top10000(top)
    chart_why_not(top)


if __name__ == "__main__":
    main()
