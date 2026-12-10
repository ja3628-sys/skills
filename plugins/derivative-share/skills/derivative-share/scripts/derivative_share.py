#!/usr/bin/env python3
"""derivative-share: how much of a film list is derivative, counted three ways.

Reads one CSV with a row per film. Needs a year (or release_date) column and a
label column (category, label or type) or a derivative column (1/0, yes/no).
Optional columns add lenses:
  revenue (or gross, box_office)  -> share of the money, and share of each year's top N
  vote_count (or votes)           -> vote floors 50 / 200 / 1,000 in the robustness check
  genres (separated by |)         -> --genre to run on one genre
  reason (with category)          -> splits sequels and brands into finer labels

Two steps:
  python3 derivative_share.py FILE.csv --list-labels
  python3 derivative_share.py FILE.csv --derivative "label one" --derivative "label two" --out DIR

Writes DIR/report.md, DIR/by_year.csv, DIR/robustness.csv and DIR/chart.svg.
Standard library only; nothing is sent anywhere.
"""
import argparse, csv, os, re, sys
from collections import Counter, defaultdict

FLOORS = [(0, '50'), (200, '200'), (1000, '1,000')]  # a film passes floor f when votes >= f (0 keeps all)
SPLIT = {  # finer labels from the reason column (the originality-index midterm coding)
    'sequel': [('later film', 'Later film in a series'), (r'remake|reboot|remade|based on movie', 'Remake or reboot'), ('', 'Spin-off, prequel, other sequel')],
    'brand': [(r'comic|graphic novel|manga|cartoon', 'Based on comics, manga, cartoons'), (r'tv series|web series', 'Based on a TV or web series'), ('', 'Based on games, toys, rides')],
    'original': [('first film', 'First film of a series'), ('', 'Everything else (original)')],
}


def die(msg):
    sys.exit('derivative-share: ' + msg)


def read(path):
    if not os.path.isfile(path):
        die(f'no file at {path}. Give the full path to a .csv file.')
    with open(path, newline='', encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    if not rows:
        die('the file has a header but no rows.')
    cols = {c.strip().lower(): c for c in rows[0].keys() if c}
    pick = lambda *names: next((cols[n] for n in names if n in cols), None)
    c = dict(year=pick('year'), date=pick('release_date', 'date'), label=pick('category', 'label', 'type'),
             deriv=pick('derivative'), reason=pick('reason'), rev=pick('revenue', 'gross', 'box_office'),
             votes=pick('vote_count', 'votes'), genres=pick('genres', 'genre'), title=pick('title', 'name'))
    if not (c['year'] or c['date']) or not (c['label'] or c['deriv']):
        die('the file needs a year (or release_date) column and a category/label/type or derivative column. '
            f'Columns found: {", ".join(cols)}')
    films, skipped = [], 0
    for r in rows:
        y = (r.get(c['year']) if c['year'] else (r.get(c['date']) or '')[:4]) or ''
        try:
            y = int(str(y).strip()[:4])
        except ValueError:
            skipped += 1
            continue
        if c['label']:
            lab = (r.get(c['label']) or '').strip() or '(blank)'
            if c['reason'] and lab.lower() in SPLIT:
                why = (r.get(c['reason']) or '').lower()
                lab = next(name for pat, name in SPLIT[lab.lower()] if not pat or re.search(pat, why))
        else:
            lab = 'derivative' if str(r.get(c['deriv']) or '').strip().lower() in ('1', 'true', 'yes', 'y') else 'original'
        num = lambda k: float(r.get(c[k]) or 0) if c[k] and re.fullmatch(r'\s*-?[\d.]+\s*', str(r.get(c[k]) or '')) else 0.0
        films.append(dict(y=y, lab=lab, rev=num('rev'), votes=num('votes') if c['votes'] else None,
                          genres=[g.strip() for g in (r.get(c['genres']) or '').split('|') if g.strip()] if c['genres'] else [],
                          title=(r.get(c['title']) or '') if c['title'] else ''))
    if not films:
        die('no row had a readable year.')
    return films, c, skipped


def eras(films):
    y0, y1 = min(f['y'] for f in films), max(f['y'] for f in films)
    if y1 - y0 >= 19:
        return (y0, y0 + 9), (y1 - 9, y1)
    mid = (y0 + y1) // 2
    return (y0, mid), (mid + 1, y1)


def share(films, a, b, deriv, lens, floor=0, N=20):
    """Share labelled derivative among films of years a..b, under one lens."""
    keep = [f for f in films if a <= f['y'] <= b and (f['votes'] is None or f['votes'] >= floor)]
    if lens == 'films':
        return (sum(f['lab'] in deriv for f in keep) / len(keep)) if keep else None
    paid = [f for f in keep if f['rev'] > 0]
    if lens == 'money':
        tot = sum(f['rev'] for f in paid)
        return sum(f['rev'] for f in paid if f['lab'] in deriv) / tot if tot else None
    top = []  # lens == 'top': each year's N highest grossers, pooled
    by = defaultdict(list)
    for f in paid:
        by[f['y']].append(f)
    for y in by:
        top += sorted(by[y], key=lambda f: -f['rev'])[:N]
    return sum(f['lab'] in deriv for f in top) / len(top) if top else None


pc = lambda x: '–' if x is None else f'{round(x * 100)}%'


def svg_chart(films, deriv, lenses, N, path):
    """Three lines over time, told apart by dash and direct label as well as colour."""
    ys = sorted({f['y'] for f in films})
    W, H, l, r, t, b = 900, 420, 48, 110, 16, 34
    x = lambda v: l + (v - ys[0]) / max(1, ys[-1] - ys[0]) * (W - l - r)
    y = lambda v: t + (1 - v) * (H - t - b)
    style = {'films': ('#1f68c4', '', 2.4, 'All films'), 'money': ('#b8461a', '9 4', 2.6, 'Money'), 'top': ('#0f7a57', '', 3.4, f'Top {N}')}
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d" font-family="Helvetica, Arial, sans-serif">',
           '<title id="t">Share labelled derivative by year</title>',
           f'<desc id="d">Lines for {", ".join(style[k][3].lower() for k in lenses)}, {ys[0]} to {ys[-1]}. Numbers are in by_year.csv.</desc>',
           f'<rect width="{W}" height="{H}" fill="#fff"/>']
    for v in (0, .25, .5, .75, 1):
        out.append(f'<line x1="{l}" x2="{W - r}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#dfe2e6"/>'
                   f'<text x="{l - 6}" y="{y(v) + 4:.1f}" text-anchor="end" font-size="12" fill="#5f646b">{int(v * 100)}%</text>')
    step = 10 if ys[-1] - ys[0] > 20 else 5 if ys[-1] - ys[0] > 8 else 1
    for yr in range((ys[0] // step + (ys[0] % step > 0)) * step, ys[-1] + 1, step):
        out.append(f'<text x="{x(yr):.1f}" y="{H - 10}" text-anchor="middle" font-size="12" fill="#5f646b">{yr}</text>')
    used = []
    for k in lenses:
        col, dash, sw, name = style[k]
        pts = [(yr, share(films, yr, yr, deriv, k, 0, N)) for yr in ys]
        pts = [(a, v) for a, v in pts if v is not None]
        if not pts:
            continue
        out.append(f'<polyline fill="none" stroke="{col}" stroke-width="{sw}" stroke-dasharray="{dash}" stroke-linejoin="round" '
                   f'points="{" ".join(f"{x(a):.1f},{y(v):.1f}" for a, v in pts)}"/>')
        ly = y(pts[-1][1]) + 4
        while any(abs(u - ly) < 15 for u in used):
            ly += 15
        used.append(ly)
        out.append(f'<text x="{x(ys[-1]) + 8:.1f}" y="{ly:.1f}" font-size="13" font-weight="bold" fill="{col}">{name}</text>')
    out.append('</svg>')
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('csv')
    ap.add_argument('--list-labels', action='store_true', help='print the labels found, with counts, and stop')
    ap.add_argument('--derivative', action='append', help='a label to count as derivative, exactly as --list-labels prints it; repeat the flag for each label')
    ap.add_argument('--out', default='derivative-share-output', help='folder for the results (made if missing)')
    ap.add_argument('--top', type=int, default=20, help="size of each year's top list (default 20)")
    ap.add_argument('--threshold', type=float, default=3, help='points of change that count as up or down (default 3)')
    ap.add_argument('--genre', help='run on films of one genre only')
    a = ap.parse_args()

    films, cols, skipped = read(a.csv)
    if a.genre:
        films = [f for f in films if a.genre.lower() in (g.lower() for g in f['genres'])]
        if not films:
            die(f'no film has the genre "{a.genre}".')
    labels = Counter(f['lab'] for f in films)
    if a.list_labels or not a.derivative:
        print(f'{len(films)} films, {min(f["y"] for f in films)}–{max(f["y"] for f in films)}'
              + (f' ({skipped} rows skipped: no readable year)' if skipped else '') + '. Labels:')
        for lab, n in labels.most_common():
            print(f'  {n:6d}  {lab}')
        print('Lenses available: films' + (', money, top N' if any(f['rev'] > 0 for f in films) else ' (no revenue column, so no money or top N)')
              + ('; vote floors' if cols['votes'] else ''))
        if not a.derivative:
            print('Next: run again with one --derivative "label" for each label that counts as derivative.')
        return
    deriv = {s.strip() for s in a.derivative if s.strip()}
    unknown = deriv - set(labels)
    if unknown:
        die(f'these labels are not in the file: {", ".join(sorted(unknown))}. Run --list-labels to see them.')

    os.makedirs(a.out, exist_ok=True)
    E1, E2 = eras(films)
    has_rev = any(f['rev'] > 0 for f in films)
    lenses = ['films'] + (['money', 'top'] if has_rev else [])
    name = {'films': 'All films', 'money': 'Money (revenue)', 'top': f"Each year's top {a.top}"}

    with open(os.path.join(a.out, 'by_year.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['year', 'films', 'derivative_films'] + [f'share_{k}' for k in lenses])
        for yr in sorted({x['y'] for x in films}):
            fy = [x for x in films if x['y'] == yr]
            w.writerow([yr, len(fy), sum(x['lab'] in deriv for x in fy)] +
                       [('' if (v := share(films, yr, yr, deriv, k, 0, a.top)) is None else round(v, 4)) for k in lenses])

    # Robustness: the operator's definition, the same minus each label in turn, every vote floor, three top sizes.
    defs = [('Your definition', deriv)] + [(f'Without "{d}"', deriv - {d}) for d in sorted(deriv) if len(deriv) > 1]
    floors = FLOORS if cols['votes'] else [(0, 'all')]
    rows, tally = [], {k: Counter() for k in lenses}
    for k in lenses:
        for N in ([10, a.top, 50] if k == 'top' else [a.top]):
            for dn, dset in defs:
                for fl, fn in floors:
                    s1, s2 = share(films, *E1, dset, k, fl, N), share(films, *E2, dset, k, fl, N)
                    if s1 is None or s2 is None:
                        continue
                    d = (s2 - s1) * 100
                    verdict = 'up' if d > a.threshold else 'down' if d < -a.threshold else 'flat'
                    tally[k][verdict] += 1
                    rows.append([name[k] if k != 'top' else f"Each year's top {N}", dn, fn, round(s1, 4), round(s2, 4), round(d, 1), verdict])
    with open(os.path.join(a.out, 'robustness.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['lens', 'definition', 'vote_floor', 'start_share', 'end_share', 'change_points', 'verdict'])
        w.writerows(rows)

    svg_chart(films, deriv, lenses, a.top, os.path.join(a.out, 'chart.svg'))

    up = lambda k: tally[k]['up'] > sum(tally[k].values()) / 2
    if not has_rev:
        verdict = ('More of what gets made carries the label than at the start, in most settings.' if up('films')
                   else 'What gets made is about as derivative as at the start, or less, in most settings.')
    elif not up('films') and (up('money') or up('top')):
        verdict = ('The label does not rise across everything made, but it does rise in the money and among the '
                   'most-seen films. A feeling that films are more derivative would match what audiences pay for, '
                   'not what gets made.')
    elif up('films'):
        verdict = 'The label rises across everything made, not only at the top.'
    else:
        verdict = 'The label does not rise in what gets made, in the money, or at the top.'

    lines = [f'# Derivative share: {os.path.basename(a.csv)}' + (f' ({a.genre})' if a.genre else ''), '',
             f'{len(films):,} films, {min(f["y"] for f in films)}–{max(f["y"] for f in films)}. '
             f'Counted as derivative: {", ".join(sorted(deriv))}. Start {E1[0]}–{E1[1]}, end {E2[0]}–{E2[1]}.', '',
             '## Three ways of counting', '', '| Lens | Start | End | Change |', '|---|---|---|---|']
    for k in lenses:
        s1, s2 = share(films, *E1, deriv, k, 0, a.top), share(films, *E2, deriv, k, 0, a.top)
        ch = '–' if s1 is None or s2 is None else f'{(s2 - s1) * 100:+.0f} pts'
        lines.append(f'| {name[k]} | {pc(s1)} | {pc(s2)} | {ch} |')
    lines += ['', '## Does it hold?', '',
              f'Recomputed under {len(defs)} definition(s) (yours, and yours without each label in turn)'
              + (', three vote floors' if cols['votes'] else '') + (', and top 10, 20 and 50' if has_rev else '')
              + f'. A change of more than {a.threshold:g} points counts as up or down.', '']
    for k in lenses:
        t = tally[k]
        lines.append(f'- {name[k] if k != "top" else "The top (10, " + str(a.top) + ", 50)"}: up in {t["up"]} of {sum(t.values())} settings, flat in {t["flat"]}, down in {t["down"]}.')
    few = min(sum(E1[0] <= f['y'] <= E1[1] for f in films), sum(E2[0] <= f['y'] <= E2[1] for f in films))
    lines += ['', '## Verdict', '', verdict, '', '## Limits', '',
              f'- Only {few} films in one of the two periods: treat these shares as an illustration, not a finding.' if few < 100 else None,
              '- The labels are only as good as the file: a count of labels says what a film is, not whether it feels new.',
              '- A share of revenue shows where money went, not how many people went; gross is not profit.' if has_rev else '- With no revenue column there is no money lens and no top list.',
              '- Films with no revenue are left out of the money and top lenses, which tends to undercount small films.' if has_rev else '',
              '- Higher vote floors keep the films people still rate today.' if cols['votes'] else '',
              '', 'Files: by_year.csv (share by year), robustness.csv (every setting), chart.svg (the three lenses over time).']
    with open(os.path.join(a.out, 'report.md'), 'w', encoding='utf-8') as f:
        f.write(re.sub(r'\n{3,}', '\n\n', '\n'.join(x for x in lines if x is not None)) + '\n')
    print(f'Wrote {a.out}/report.md, by_year.csv, robustness.csv, chart.svg')
    print(verdict)


if __name__ == '__main__':
    main()
