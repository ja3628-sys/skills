---
name: derivative-share
description: Measure how much of a list of films is derivative (sequels, remakes, franchise and brand films), counted three ways (share of all films, share of the money, share of each year's top grossers), and test whether the change holds under other definitions and vote floors. Use when someone has a CSV of films with years and labels and asks whether films have become more derivative, unoriginal or franchise-driven, or wants the derivative share of a catalogue over time.
---

# derivative-share: is the list more derivative, and where?

People often feel that films have become more derivative. This skill tests that feeling against a
film list the operator supplies, three ways at once:

- **All films:** the share of everything in the list that carries a derivative label.
- **Money:** the share of revenue those films took (needs a revenue column).
- **The top:** the share of each year's highest grossers (needs revenue; 20 by default).

The three often disagree, and that disagreement is the finding. In the author's own data (12,308
American films from TMDb, 1980–2025), the label barely moved across all films (15% to 17%) while it rose
from 29% to 71% of the money and from 26% to 79% of each year's top 20.

`scripts/derivative_share.py`, in this skill's folder, does all the counting. Run it by its full path.
It uses only the Python 3 standard library (3.8 or newer), reads one CSV, and sends nothing anywhere.

## How to run it with the operator

Work one step at a time. At every step, say what you recommend and why in a sentence, then let
the operator decide. Never choose for them on a question about their own data.

### 1. Find the file

Ask where their CSV is. Never assume a folder or a file name.

The file needs one row per film with:
- a **year** column (or `release_date`);
- a **label** column (`category`, `label` or `type`), or a `derivative` column of 1/0 or yes/no.

Optional columns each add something:
- `revenue` (or `gross`, `box_office`) adds the money and top lenses;
- `vote_count` (or `votes`) adds vote floors to the robustness check;
- `genres`, separated by `|`, lets them run one genre;
- a `reason` column next to `category` splits sequels and brands into finer labels.

*Recommend:* if they have no label column yet, suggest they label a sample by hand first (even 50
films), since the labels decide everything that follows.

### 2. See the labels

```
python3 "<this skill's folder>/scripts/derivative_share.py" "<their file>" --list-labels
```

Show the labels with their counts and which lenses are available. Then propose which labels
count as derivative, one line of reasoning each:
- Sequels, prequels, remakes, reboots, spin-offs, and adaptations of comics, TV, games and toys:
  propose **yes**.
- "Original", stand-alone, and the **first** film of a series: propose **no**. Say that the first
  film of a series is debatable, and that the check in step 4 tests leaving labels out.
- Book adaptations, true stories and plays: propose **no**, and say that some studies count them
  as derivative.

Ask the operator to confirm or change the list. Use their answer exactly.

### 3. Choose the settings

The defaults are these:
- compare the **first ten years with the last ten** (halves the range if it spans under 20 years);
- "the top" is each year's **top 20**;
- a change of **more than 3 points** counts as up or down;
- all genres.

*Recommend:* keep the defaults for a first run. Change them only to answer a question they
already have (one genre, a stricter threshold, a smaller top for a small catalogue). Ask where to
save the results; recommend a new folder beside their CSV.

### 4. Run it

```
python3 "<this skill's folder>/scripts/derivative_share.py" "<their file>" \
  --derivative "<label>" --derivative "<label>" ... \
  --out "<folder>" [--top 20] [--threshold 3] [--genre "<genre>"]
```

One `--derivative` per label, spelled exactly as step 2 printed it. Labels may contain commas.

It writes four files to the folder:
- `report.md`: the three lenses at start and end, the robustness counts, a verdict and limits;
- `by_year.csv`: the share for each lens, every year;
- `robustness.csv`: every setting tried, with its change and verdict;
- `chart.svg`: the three lenses over time, told apart by line style and label as well as colour.

The robustness check reruns the comparison under the operator's definition, the same definition
without each label in turn, three vote floors (50, 200, 1,000) if there is a vote column, and top
10, 20 and 50 if there is revenue.

### 5. Report back

Read `report.md` and give the operator:
- the three-row table;
- the robustness line for each lens;
- the verdict;
- the limits that apply.

Take every number from the report. Do not round them differently, and never add a number the
script did not print. Point to the four files by path.

Then recommend one next step that fits what came back:
- **All films flat, money or top up:** this is the pattern the skill was built to find. Suggest
  checking a handful of top films' labels by hand, to be sure the rise is not a labelling artefact.
- **The change depends on one label** (it turns flat when that label is left out): name the label,
  and suggest deciding about it explicitly.
- **Few films in a period:** the report says so; suggest more data before drawing a conclusion.
- **No revenue column:** suggest adding revenue, since the money and top lenses are where
  derivative films usually show up.
- **A question about one genre:** suggest rerunning with `--genre`.

## What it cannot do

- It counts labels; it cannot tell whether a film feels new. The labels are the operator's.
- A share of revenue is where money went, not how many people went. Gross is not profit, and
  revenue is not adjusted for inflation (shares within a year are unaffected).
- Films with no revenue drop out of the money and top lenses, which undercounts small films.
- It does not fetch data. The operator brings the CSV.

## When something goes wrong

- **"no file at …":** ask for the full path again; quote paths that contain spaces.
- **"needs a year … and a … label column":** the message lists the columns it found. Ask which
  column holds the year and which the label, and suggest renaming them to `year` and `category`.
- **"these labels are not in the file":** rerun `--list-labels` and copy the spelling exactly.
- **"no film has the genre …":** genres must match the file's spelling; list a few from the file.
