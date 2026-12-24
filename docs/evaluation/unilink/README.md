# UniLink's evaluation

UniLink reads a proposal, says what it is missing, and suggests other teams whose work could fill the gap. This folder is how we find out whether it does that better than simpler methods (IR-1457, part of IR-1452).

**Nothing has been measured yet.** UniLink's matching isn't finished (IR-1456), no model or budget is approved, and nobody has rated anything.

Everything here uses public UK and US awards. A result is never a finding about CIT-U research ([ADR-023](../../adr/023-retrieval-quality-evaluation.md)).

| File | What it is |
|---|---|
| [`corpus-v1.lock.json`](corpus-v1.lock.json) | Which awards and papers are used, and on which side. Identifiers and checksums, no text |
| [`LICENCES.md`](LICENCES.md) | Every source's licence, and what it lets us do |
| [`RATING_GUIDE.md`](RATING_GUIDE.md) | For raters, and for whoever runs the rating |
| [`practice-v1.json`](practice-v1.json) | 50 made-up practice items |

## What is compared

Each system gets the same inputs and the same 600 projects. An input's own project is taken out, and only other fields count.

| System | How it works |
|---|---|
| Similarity | The projects whose text is closest in meaning |
| One prompt | One request to the same strong model, with the 50 closest projects in it |
| UniLink | Reads the proposal, finds its gaps, then searches for each gap |

## The steps

Run from `backend/`. `DIR` is a folder **outside the repository**: it holds text we may not redistribute.

```bash
# 1. read exactly the locked awards, papers and benchmarks, then check them
python manage.py load_unilink_corpus --cache DIR --fetch --lock ../docs/evaluation/unilink/corpus-v1.lock.json
python manage.py load_unilink_corpus --cache DIR --lock ../docs/evaluation/unilink/corpus-v1.lock.json --dry-run

# 2. optional: load them into a database of their own (create and migrate it first)
DB_NAME=iris_unilink_eval python manage.py load_unilink_corpus --cache DIR --lock LOCK

# 3. what a run would cost. This is the default, and it sends nothing
python manage.py eval_unilink --lock LOCK --cache DIR --side development \
    --model VENDOR/MODEL --marker-model OTHER/MODEL --price VENDOR/MODEL=IN,OUT ...

# 4. a paid run: needs admission, prices, a call limit and an approved budget
python manage.py eval_unilink ... --run --call-cap N --out RUN.jsonl
python manage.py eval_unilink ... --resume RUN.jsonl --call-cap N      # after a crash

# 5. score a stored run. Calls no model
python manage.py eval_unilink --lock LOCK --cache DIR --score RUN.jsonl --report REPORT.md
```

For scale, on 2026-12-24 the estimate was about US$20 for one development run and US$41 for the test run, with `claude-sonnet-5.6` as an example model. Nobody has approved a model.

`--providers fake --systems similarity,one_prompt --run` rehearses the whole path for free. It measures nothing, and the report says so.

## The test set runs once

1. Change prompts on the development side only.
2. When they are final, freeze: `eval_unilink --side test ... --freeze FREEZE.json`. It records the code, models and lock.
   The code includes the pass marks and the scoring.
3. Run once with `--side test --run --frozen FREEZE.json`. The run is recorded in `corpus-v1.test-run.json` beside the lock: **commit that file**. A second run is refused, even under a new freeze, and so is a run after the code, models or lock changed. Resuming the same run is allowed.

If practice shows rating takes twice as long as planned, add `--inputs-each 10` to the freeze and the run. That is the ticket's 30 test inputs: 10 UK awards, 10 US awards and 10 ideas.

It also refuses to start while a volunteer idea is missing or a hidden need was never checked by a person.

## Adding the volunteer ideas

Twenty people outside the matching team each write a short project idea. Put them in a JSON file outside the repository, as a list of `{"key": "idea:1", "volunteer": "V1", "field": "ecology", "title": "...", "text": "..."}`. `volunteer` is a code, never a name. `field` is one of the lock's 12, so projects from the idea's own field can be left out. Then:

```bash
python manage.py load_unilink_corpus --cache DIR --lock LOCK --volunteer-ideas IDEAS.json
```

It places five on the development side and fifteen on the test side, with no volunteer on both, and stores only the field and a checksum.
