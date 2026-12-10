---
name: derivative-share
description: Measure how derivative a list of films is, three ways - share of films made, share of the money, and share of each year's top N - from any CSV with a year and a label (sequel, remake, brand, original, or derivative 1/0), then test whether the trend holds under other definitions, vote floors and top sizes. Use when someone asks whether films (or any releases) have become more derivative, more sequel- or franchise-heavy, or wants the share of sequels, remakes or IP over time from their own data.
---

# derivative-share: is the list more derivative, and where?

The feeling that films have become derivative can be true in one place and false in another. This skill
counts it three ways from one CSV, because they often disagree:

- **films made**: the share of all films carrying a derivative label;
- **money paid**: the share of all revenue those films took;
- **the top N**: the share of each year's N highest-grossing films.

`scripts/derivative_share.py` (in this skill's folder) does the counting with plain Python 3.8+. Nothing
needs installing. Run it with the absolute path to that script.

## 1. Get the file

Ask the user where their CSV is. Never assume a folder; the file is theirs and can be anywhere. It needs
one row per film with:

- **required:** `year` (or `release_date` / `date`) and `category` (or `label` / `type`), or a
  `derivative` column holding 1/0, yes/no or true/false;
- **optional:** `revenue` (or `gross` / `box_office`), `vote_count` (or `votes`), `title`.

Column names are matched without regard to case. Without revenue, only the films-made lens runs. Say so.

If the user has no file, tell them what one needs, and that sources such as TMDb's API, The Numbers or a
hand-coded sample can supply one. Do not fetch data for them unless they ask, and then follow the
source's terms.

## 2. Agree what counts as derivative

Run `python3 <script> <csv> --list-labels`. It prints every label, its count, and which ones the script
would count by default (every label that does not look like "original"). Show the user the list, and ask
which labels they count as derivative. This is their decision, not a fact in the data: a novel
adaptation is original in some studies and derivative in others. Ask also for the size of "the top"
(default 20) and, if there is a vote column, a vote floor (default 0).

## 3. Run it

```
python3 <script> <csv> --count <label,label> --top 20 --floor 0 --out <folder>
```

Without `--out`, the results go to a folder named `derivative-share-<file name>` beside the CSV. Tell
the user where. It writes:

- `summary.md`: what was asked, what came back, and the limits;
- `shares_by_year.csv` and `shares_by_period.csv` (5-year periods);
- `robustness.csv`: the first-to-last change under each definition, vote floor and top size, marked
  up, flat or down (a change of more than 3 points counts as up or down);
- `chart.svg`: the three shares by year, each line labelled by name and drawn differently, so colour is
  not the only cue. Its title and description are readable by screen readers.

The first and last ten years are compared when the data spans twenty years or more. Shorter data is
split in half. Say which periods were compared.

## 4. Report

Lead with the three lenses side by side, first period against last. Then say how many robustness
settings agree. Then give the limits from the summary. Keep the user's question in view: if the share of
films made is flat but the money and the top rise, say plainly that the derivative turn is in where
money and attention go, not in what is made.

Do not round away a disagreement, and do not call a share of revenue a share of audience. A label says
what a film is, not whether it feels new. If the user wants to measure that, say this skill cannot.

## When something goes wrong

- *"needs a year ... and a category"*: show them the columns it printed, and ask which ones hold the
  year and the label. Renaming a column header is enough.
- *"These labels are not in the file"*: re-run `--list-labels`; labels are matched in lower case.
- *"--floor needs a vote_count"*: drop `--floor`, or add a votes column.
