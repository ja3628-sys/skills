# derivative-share

A Claude plugin that measures how derivative a list of films is, three ways: the share of films
made that carry a derivative label (sequel, remake, brand...), the share of the money those films
took, and their share of each year's top N grossers. It then checks whether the trend holds under
other definitions, vote floors and sizes of "the top", because the three often disagree.

## Install

**Claude Code**

```
/plugin marketplace add ja3628-sys/skills
/plugin install derivative-share@ja3628-sys-plugins
```

Then quit Claude Code and start it again.

**Cowork**: Customize, Plugins, Add marketplace, and paste `ja3628-sys/skills`.
Then install `derivative-share` from it, and start a new chat.

Then ask, for example: *"Has my film list become more derivative? The file is ~/Desktop/films.csv."*

## What you supply

- **Python 3.8 or newer.** macOS and Linux usually have it (`python3 --version`); otherwise get it from
  [python.org](https://www.python.org/downloads/). Nothing else to install: the script uses only the
  standard library.
- **One CSV of films, one row per film**, with:
  - required: `year` (or `release_date`) and `category` (or `label`), or a `derivative` column of 1/0;
  - optional: `revenue` (or `gross`), `vote_count` (or `votes`), `genres` (separated by `|`), `title`;
    a `reason` column beside `category` splits sequels and brands into finer labels.

  Column names can be in any case. You can build one from [TMDb's API](https://developer.themoviedb.org/docs)
  (free key, follow its attribution terms), [The Numbers](https://www.the-numbers.com/), or code a
  sample by hand. No API key is needed by the plugin itself.
- **Your definition**: the plugin lists your labels, recommends which ones count as derivative, and
  asks you to confirm. It never decides for you.

It writes `report.md`, `by_year.csv`, `robustness.csv` and `chart.svg` into a folder you choose
(it suggests one beside your CSV). The robustness check reruns the comparison under your
definition with each label left out in turn, at vote floors of 50, 200 and 1,000 if you have
votes, and for each year's top 10, 20 and 50 if you have revenue. You can run one genre with
`--genre`.

## What it cannot do

- It does not label films for you. The labels in your file are the definition, so check them.
- A label says what a film is, not whether it feels new. It cannot measure resemblance, critics'
  language or how audiences feel.
- Revenue is taken as given, usually not adjusted for inflation. Shares within a year hold up; raw
  totals across years do not. A share of revenue is a share of money, not of attendance.
- Films with no revenue drop out of the money and top-N lenses, which usually undercounts small films.

## Where it comes from

Built for a final project in Coding for Media Studies (Columbia University School of the Arts, fall
2026), on whether American films have become more derivative since 1980. On that project's first
list, 12,308 TMDb films, sequels and brand films went from 15.5% to 16.7% of films made between
1980–1989 and 2016–2025, but from 28.5% to 70.9% of the money and from 26% to 79% of each year's
top 20. The finished project, *The Originality Index*, compares other years and counts only films
that follow an earlier film, so its figures differ: 25% of each year's top 20 in 1975–1979 and 76%
in 2020–2025.

## License

MIT, © 2026 Justin Anderson. See [LICENSE](LICENSE).
