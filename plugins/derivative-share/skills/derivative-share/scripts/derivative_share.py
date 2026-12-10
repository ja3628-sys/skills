#!/usr/bin/env python3
"""derivative_share.py: how much of a film list is derivative, counted three ways.

Reads one CSV of films (one row per film) and writes, into an output folder:
  shares_by_year.csv    share labelled derivative among films made, money paid, and each year's top N
  shares_by_period.csv  the same in 5-year periods
  robustness.csv        first vs last period under other definitions, vote floors and top sizes
  chart.svg             the three shares by year, one line each
  summary.md            what was asked, what came back, and the limits

Columns (names are matched without regard to case):
  required: year (or release_date / date, YYYY-...) and category (or label / type),
            or a derivative column holding 1/0, yes/no or true/false
  optional: revenue (or gross / box_office), vote_count (or votes), title

Plain Python 3.8+, nothing to install.

  python3 derivative_share.py films.csv --list-labels
  python3 derivative_share.py films.csv --count sequel,brand --top 20 --floor 0 --out results/
"""
import argparse
import csv
import os
import sys
from collections import defaultdict

ORIGINAL_HINTS = ("orig", "none", "no", "0", "false", "standalone", "stand-alone")


def find(header, *names):
    low = [h.strip().lower() for h in header]
    for n in names:
        if n in low:
            return low.index(n)
    return -1


def number(s):
    try:
        return float(str(s).replace(",", "").replace("$", "").strip() or 0)
    except ValueError:
        return 0.0


def load(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    if not rows:
        sys.exit("The file is empty.")
    head, body = rows[0], rows[1:]
    cy, cd = find(head, "year"), find(head, "release_date", "date")
    cc, cdv = find(head, "category", "label", "type"), find(head, "derivative")
    cv, cvt, ct = find(head, "revenue", "gross", "box_office"), find(head, "vote_count", "votes"), find(head, "title", "name")
    if (cy < 0 and cd < 0) or (cc < 0 and cdv < 0):
        sys.exit("The file needs a 'year' (or 'release_date') column and a 'category' (or 'derivative') column. "
                 f"Its columns are: {', '.join(head)}")
    films, skipped = [], 0
    for r in body:
        r = r + [""] * (len(head) - len(r))
        raw = (r[cy] if cy >= 0 else r[cd][:4]).strip()
        try:
            year = int(raw[:4])
        except ValueError:
            skipped += 1
            continue
        if cc >= 0:
            label = r[cc].strip().lower() or "(blank)"
        else:
            label = "derivative" if r[cdv].strip().lower() in ("1", "yes", "true", "y") else "original"
        films.append({"year": year, "label": label, "rev": number(r[cv]) if cv >= 0 else 0.0,
                      "votes": number(r[cvt]) if cvt >= 0 else None, "title": r[ct] if ct >= 0 else ""})
    if not films:
        sys.exit("No row had a usable year.")
    return films, {"revenue": cv >= 0, "votes": cvt >= 0, "skipped": skipped}


def default_count(labels):
    return {l for l in labels if not any(l == h or l.startswith(h) for h in ORIGINAL_HINTS)}


def shares(films, years, on, floor, top_n):
    """Pooled shares over the given years: films made, money paid, each year's top N."""
    ys = set(years)
    sel = [f for f in films if f["year"] in ys and (f["votes"] is None or f["votes"] >= floor)]
    n = len(sel)
    d = sum(f["label"] in on for f in sel)
    paid = [f for f in sel if f["rev"] > 0]
    money = sum(f["rev"] for f in paid)
    dmoney = sum(f["rev"] for f in paid if f["label"] in on)
    tn = td = 0
    for y in ys:
        top = sorted((f for f in paid if f["year"] == y), key=lambda f: -f["rev"])[:top_n]
        tn += len(top)
        td += sum(f["label"] in on for f in top)
    return {"films": n, "derivative_films": d, "share_films": d / n if n else None,
            "films_with_revenue": len(paid), "revenue_total": money, "revenue_derivative": dmoney,
            "share_money": dmoney / money if money else None,
            "top_films": tn, "top_derivative": td, "share_top": td / tn if tn else None}


def pct(x):
    return "–" if x is None else f"{x * 100:.1f}%"


def write_csv(path, rows, keys):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k in keys})


def svg_chart(by_year, top_n, has_rev, W=900, H=420):
    y0, y1 = by_year[0]["year"], by_year[-1]["year"]
    m = {"l": 48, "r": 86, "t": 16, "b": 34}
    x = lambda v: m["l"] + (v - y0) / ((y1 - y0) or 1) * (W - m["l"] - m["r"])
    y = lambda v: m["t"] + (1 - v) * (H - m["t"] - m["b"])
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d" font-family="Helvetica, Arial, sans-serif">',
           '<title id="t">Share labelled derivative, by year</title>',
           f'<desc id="d">Three lines from {y0} to {y1}: share of films made (solid blue), of money paid (dashed orange), and of each year\'s top {top_n} (thick green).</desc>',
           f'<rect width="{W}" height="{H}" fill="#fff"/>']
    for t in (0, .25, .5, .75, 1):
        out.append(f'<line x1="{m["l"]}" x2="{W - m["r"]}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="#dfe2e6"/>'
                   f'<text x="{m["l"] - 6}" y="{y(t) + 4:.1f}" text-anchor="end" font-size="12" fill="#5f646b">{int(t * 100)}%</text>')
    step = 10 if y1 - y0 > 20 else 5 if y1 - y0 > 8 else 1
    for yr in range((y0 + step - 1) // step * step, y1 + 1, step):
        out.append(f'<text x="{x(yr):.1f}" y="{H - 10}" text-anchor="middle" font-size="12" fill="#5f646b">{yr}</text>')
    lines = [("share_films", "#1f68c4", "", 2.4, "Made")]
    if has_rev:
        lines += [("share_money", "#b8461a", "9 4", 2.6, "Money"), ("share_top", "#0f7a57", "", 3.4, f"Top {top_n}")]
    used = []
    for key, col, dash, sw, lab in lines:
        pts = [(r["year"], r[key]) for r in by_year if r[key] is not None]
        if not pts:
            continue
        out.append(f'<polyline fill="none" stroke="{col}" stroke-width="{sw}" stroke-dasharray="{dash}" stroke-linejoin="round" '
                   f'points="{" ".join(f"{x(a):.1f},{y(b):.1f}" for a, b in pts)}"/>')
        ly = y(pts[-1][1]) + 4
        while any(abs(u - ly) < 14 for u in used):
            ly += 14
        used.append(ly)
        out.append(f'<text x="{x(y1) + 6:.1f}" y="{ly:.1f}" font-size="13" font-weight="bold" fill="{col}">{lab}</text>')
    out.append("</svg>")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", help="the film CSV, one row per film")
    ap.add_argument("--count", help="comma-separated labels that count as derivative (default: every label that does not look like 'original')")
    ap.add_argument("--top", type=int, default=20, help="size of each year's top, by revenue (default 20)")
    ap.add_argument("--floor", type=float, default=0, help="keep films with at least this many votes (default 0; needs a vote_count column)")
    ap.add_argument("--out", help="output folder (default: derivative-share-<file name> beside the CSV)")
    ap.add_argument("--list-labels", action="store_true", help="print the labels and their counts, then stop")
    a = ap.parse_args()

    films, info = load(a.csv)
    counts = defaultdict(int)
    for f in films:
        counts[f["label"]] += 1
    labels = sorted(counts, key=lambda l: -counts[l])
    if a.list_labels:
        guess = default_count(labels)
        for l in labels:
            print(f"{counts[l]:>8,}  {l}{'   (counted by default)' if l in guess else ''}")
        return
    on = {s.strip().lower() for s in a.count.split(",")} if a.count else default_count(labels)
    unknown = on - set(labels)
    if unknown:
        sys.exit(f"These labels are not in the file: {', '.join(sorted(unknown))}. Its labels: {', '.join(labels)}")
    if not on:
        sys.exit("No label counts as derivative. Name them with --count, e.g. --count sequel,brand")
    if a.floor and not info["votes"]:
        sys.exit("--floor needs a vote_count (or votes) column, and this file has none.")

    years = sorted({f["year"] for f in films})
    y0, y1 = years[0], years[-1]
    if y1 - y0 >= 19:
        e1, e2 = list(range(y0, y0 + 10)), list(range(y1 - 9, y1 + 1))
    else:
        h = (y0 + y1) // 2
        e1, e2 = list(range(y0, h + 1)), list(range(h + 1, y1 + 1))

    by_year = [dict(year=y, **shares(films, [y], on, a.floor, a.top)) for y in years]
    periods = []
    for s in range(y0, y1 + 1, 5):
        span = [y for y in years if s <= y <= min(s + 4, y1)]
        if span:
            periods.append(dict(period=f"{span[0]}-{span[-1]}", **shares(films, span, on, a.floor, a.top)))

    # Robustness: the first-to-last change under nearby choices.
    defs = [("your definition", on)] + ([(f"{l} only", {l}) for l in sorted(on)] if len(on) > 1 else [])
    floors = [a.floor] + ([v for v in (50, 200, 1000) if v != a.floor] if info["votes"] else [])
    tops = sorted({a.top, 10, 20, 50})
    rob = []
    for dn, dset in defs:
        for fl in floors:
            p, q = shares(films, e1, dset, fl, a.top), shares(films, e2, dset, fl, a.top)
            lenses = [("films made", "share_films", None)]
            if info["revenue"]:
                lenses.append(("money paid", "share_money", None))
            for ln, key, _ in lenses:
                if p[key] is not None and q[key] is not None:
                    rob.append({"lens": ln, "definition": dn, "vote_floor": fl, "top_n": "", "first": p[key], "last": q[key]})
            if info["revenue"]:
                for tn in tops:
                    p2, q2 = shares(films, e1, dset, fl, tn), shares(films, e2, dset, fl, tn)
                    if p2["share_top"] is not None and q2["share_top"] is not None:
                        rob.append({"lens": f"top {tn}", "definition": dn, "vote_floor": fl, "top_n": tn, "first": p2["share_top"], "last": q2["share_top"]})
    for r in rob:
        d = round((r["last"] - r["first"]) * 100, 1)
        r["change_points"] = d
        r["verdict"] = "up" if d > 3 else "down" if d < -3 else "flat"

    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.csv)), "derivative-share-" + os.path.splitext(os.path.basename(a.csv))[0])
    os.makedirs(out, exist_ok=True)
    keys = ["films", "derivative_films", "share_films", "films_with_revenue", "revenue_total", "revenue_derivative", "share_money", "top_films", "top_derivative", "share_top"]
    write_csv(os.path.join(out, "shares_by_year.csv"), by_year, ["year"] + keys)
    write_csv(os.path.join(out, "shares_by_period.csv"), periods, ["period"] + keys)
    write_csv(os.path.join(out, "robustness.csv"), rob, ["lens", "definition", "vote_floor", "top_n", "first", "last", "change_points", "verdict"])
    with open(os.path.join(out, "chart.svg"), "w", encoding="utf-8") as f:
        f.write(svg_chart(by_year, a.top, info["revenue"]))

    first, last = shares(films, e1, on, a.floor, a.top), shares(films, e2, on, a.floor, a.top)
    tally = defaultdict(lambda: defaultdict(int))
    for r in rob:
        tally[r["lens"].split(" ")[0] if r["lens"].startswith("top") else r["lens"]][r["verdict"]] += 1
    rng = lambda e: f"{e[0]}–{e[-1]}"
    lines = [f"# Derivative share: {os.path.basename(a.csv)}", "",
             f"- Films read: {len(films):,} ({y0}–{y1}); rows skipped for having no usable year: {info['skipped']:,}.",
             f"- Counted as derivative: {', '.join(sorted(on))}. Not counted: {', '.join(l for l in labels if l not in on) or 'none'}.",
             f"- Top N: {a.top}, ranked by revenue within each year. Vote floor: {a.floor:g}{'' if info['votes'] else ' (no vote column)'}.",
             f"- Compared: {rng(e1)} against {rng(e2)}.", "", "## What came back", "",
             "| Lens | " + rng(e1) + " | " + rng(e2) + " |", "|---|---|---|",
             f"| Share of films made | {pct(first['share_films'])} | {pct(last['share_films'])} |"]
    if info["revenue"]:
        lines += [f"| Share of the money (revenue) | {pct(first['share_money'])} | {pct(last['share_money'])} |",
                  f"| Share of each year's top {a.top} | {pct(first['share_top'])} | {pct(last['share_top'])} |"]
    lines += ["", "## Does it hold?", "", "Change from the first period to the last, under each definition, vote floor and top size "
              "(more than 3 points counts as up or down):", ""]
    for lens, t in tally.items():
        total = sum(t.values())
        lines.append(f"- **{lens}**: up in {t['up']} of {total}, flat in {t['flat']}, down in {t['down']}.")
    lines += ["", "## Limits", "",
              "- A label is one lens: it says what a film is, not whether it feels new.",
              "- Revenue is taken as given (often worldwide gross, not adjusted for inflation). Shares within a year hold up; raw totals across years do not.",
              "- Films with no revenue are left out of the money and top-N lenses, which usually undercounts small films.",
              "- A share of revenue is a share of money, not of attendance.",
              "- Higher vote floors keep the films people still rate, which favours well-known titles.", "",
              "Files: shares_by_year.csv, shares_by_period.csv, robustness.csv, chart.svg."]
    with open(os.path.join(out, "summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nWrote {out}")


if __name__ == "__main__":
    main()
