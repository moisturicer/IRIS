# Rating guide

For the people who rate UniLink's results (IR-1457). Read it once, do the practice items, then keep it open while you rate.

## What this is

Several methods read a research project's public summary and suggested things: what the project offers, what it is missing, other teams worth talking to, and papers to build on. You say whether each suggestion is right. You aren't told which method made it, and please don't guess.

You will get one file, `R1.html`, `R2.html` or `R3.html`. Open it in a browser. It works offline and sends nothing. Your answers are kept in that browser until you press **Save my answers to a file** and send the file back.

**Before you start**

- Work alone. Don't discuss an item until everyone has finished.
- Judge only what the texts say. Don't look the projects up.
- Trust your reading. There is no trick and no expected number of yes answers.
- The page measures the time spent on each item. Press **Pause** when you stop. Slow is fine.
- Use the note for anything odd, such as a text that is cut off.

## The questions

### Worth talking?

*Would it be worth these two teams' time to talk about working together?*

Imagine introducing them by email. Say **yes** if you can finish the sentence "they should talk because one has ... and the other needs ...", or if together they could do something neither can alone.

- **Yes:** a lake project needs hourly temperature at depth. Another team builds a cheap sensor that records it and wants new places to test it.
- **No:** both projects are about water, or both use interviews. A shared topic or method alone is not enough.

### Is it missing?

*Does the project really need this, with nothing in the summary to show the team has it?* Say **no** if the work can be done without it, or if the summary shows the team already has it.

*Could the same thing be said of almost any research project?* "More funding" and "a bigger team" are **yes**. "Hourly water temperature at several depths" is **no**. The two questions are separate: a gap can be real and still be generic.

### Is it on offer?

*Does the summary really say the team has or makes this?* A planned result counts, if the summary says it will be made. One wrong part makes the whole offer wrong: forty sensors "tested in cold lakes" is **no** when the summary says cold lakes are still being looked for.

### Could it build on this?

*Could the project build on this paper: continue it, or extend its method, data or result?* You should be able to name the next step the project would add. Being about the same subject is not enough.

### Does it fill the need?

*How much of the need does the other team's work fill?*

| Answer | When |
|---|---|
| **All of it** | The right thing, at the right scale, place and time |
| **Part of it** | The right thing at the wrong scale, place or time, or the summary doesn't say whether it fits |
| **None** | Only the same topic |

*Do the two quotes support the reason given?* Read the quotes alone. If the reason says more than they do, answer **no**, even if you think the reason is true. Some items have no reason and don't ask this.

## When you can't decide

Choose the answer you would defend to the other raters, and write a note. For a yes or no question, unsure means **no**.

---

## For whoever runs the rating

**Who rates.** Three people. At least two are from outside the team and none built the matching. Give them codes, `R1` to `R3`. Names go in no file. Ask the adviser first whether outside raters and volunteers need an ethics review.

**1. Practise.** Ten made-up items of every kind, 50 in all, in [`practice-v1.json`](practice-v1.json).

```bash
python manage.py unilink_sheets --practice ../docs/evaluation/unilink/practice-v1.json --raters R1,R2,R3 --out DIR
```

Send each rater their own page. **Never send `key.json` or `sheet.json`.** When the files are back:

```bash
python manage.py unilink_sheets --read DIR ratings-*.json
```

It prints the agreement for each question, the time per item, and every item where somebody's answer differs from the author's, with the reason. Meet and go through those. The author's answers can be wrong: two are marked as close calls on purpose.

| Agreement (Krippendorff's alpha) | What to do |
|---|---|
| 0.6 or more | Go on |
| 0.4 to 0.6 | Below the aim. Settle the disagreements, make this guide clearer, and report the number |
| Below 0.4 | Rewrite the guide and practise again, on new items |

If an item takes over 150 seconds on average, twice the guess, use 30 test inputs instead of 45: add `--inputs-each 10` to the freeze and the run.

**2. Check the hidden needs, before any run on them.** The loader picks them by rule, so a person has to accept each one. One person per side is enough.

```bash
python manage.py unilink_sheets --needs test --lock LOCK --cache DIR --raters R1 --out NEEDS
python manage.py unilink_sheets --read NEEDS ratings-*.json --apply-needs --lock LOCK --cache DIR
```

A refused need is replaced by another award from the same country, which needs checking in turn. Repeat until it says 0 are left.

**3. Rate the run.** `--most` limits a kind to the hours people have, drawn evenly over the inputs. Suggested teams are never limited, because the main test needs all of them.

```bash
python manage.py unilink_sheets --items RUN --lock LOCK --cache DIR --raters R1,R2,R3 --most judged=30,match=60 --out DIR
python manage.py unilink_sheets --marks RUN --lock LOCK --cache DIR --raters R1,R2 --out MARKS
```

The second line makes the 40 hidden-need marks that two people repeat, and adds any the model couldn't make. Below 85% agreement with the model, people mark them all: make the sheet again with `--all-marks`.

**4. Score.** `python manage.py eval_unilink --score RUN --lock LOCK --cache DIR --sheet DIR --ratings ratings-*.json --marks-sheet MARKS --marks-ratings marks/ratings-*.json --report REPORT.md`. It calls no model, and refuses a sheet made from another run. Publish the report, good or bad.
