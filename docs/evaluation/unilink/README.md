# UniLink's evaluation

UniLink reads a proposal, says what it is missing, and suggests other teams whose work could fill the gap. This folder is how we find out whether it does that better than simpler methods (IR-1457, part of IR-1452).

**Nothing has been measured yet.** All three systems have been rehearsed for free with a made-up model. No real model or budget is approved, and nobody has rated anything.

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

UniLink here is the product's own code, not a copy. Each input is handed over as typed text, the way a person hands over an idea. All other test records are hidden while it runs, so UniLink's own access rules decide what it sees. Four things follow:

- It runs only in the evaluation's own database, and refuses any other.
- It reads all 600 projects once, before the first input. The readings stay in that database, so later runs with the same model and the same UniLink code don't pay for them again. A changed prompt or model needs `--read-again`, which pays again.
- If the search vendor goes down, or the budget refuses a search, the product carries on by keyword. The evaluation stops that input instead, and tries it once more.
- Only one run at a time can use the database. A second one refuses to start.

Four things it can't show:

- The test papers are titles and abstracts. In IRIS, UniLink also reads what a paper's full text leaves open, so its paper suggestions here have less to go on.
- A paper of one or two words can't be quoted, so UniLink's search never finds it. That is the right paper for 5 of the 1,300 questions in CPR-Dataset.
- For a user, UniLink first imagines the ideal offer for a gap and searches with that too. The search benchmark has no gaps, so it searches with the question alone and doesn't test that step.
- UniLink suggests at most three papers to a person. The paper benchmark asks it for five, from the eight it judged.

## The steps

Run from `backend/`. `DIR` is a folder **outside the repository**: it holds text we may not redistribute.

```bash
# 1. read exactly the locked awards, papers and benchmarks, then check them
python manage.py load_unilink_corpus --cache DIR --fetch --lock ../docs/evaluation/unilink/corpus-v1.lock.json
python manage.py load_unilink_corpus --cache DIR --lock ../docs/evaluation/unilink/corpus-v1.lock.json --dry-run

# 2. load them into a database of their own (create and migrate it first). UniLink runs there
DB_NAME=iris_unilink_eval python manage.py load_unilink_corpus --cache DIR --lock LOCK

# 3. what a run would cost. This is the default, and it sends nothing
python manage.py eval_unilink --lock LOCK --cache DIR --side development \
    --model VENDOR/MODEL --marker-model OTHER/MODEL --price VENDOR/MODEL=IN,OUT ...

# 4. rehearse everything for free, with made-up replies
DB_NAME=iris_unilink_eval python manage.py eval_unilink ... --providers fake --run --call-cap 99999 --out REHEARSAL.jsonl

# 5. a paid run: needs admission, prices, a call limit and an approved budget
DB_NAME=iris_unilink_eval python manage.py eval_unilink ... --run --call-cap N --out RUN.jsonl
DB_NAME=iris_unilink_eval python manage.py eval_unilink ... --resume RUN.jsonl --call-cap N      # after a crash

# 6. score a stored run. Calls no model
python manage.py eval_unilink --lock LOCK --cache DIR --score RUN.jsonl --report REPORT.md
```

A paid run that includes UniLink also needs `AI_UNILINK_ENABLED=True`, and `LLM_UNILINK_READ_MODEL`, `LLM_UNILINK_GAPS_MODEL` and `LLM_UNILINK_JUDGE_MODEL` set to the same model as `--model`, with no fallback. It refuses otherwise. The one-prompt system then uses UniLink's judge settings, so both have the same account, output limit and retries. Admission needs the `ingestion` and `unilink` lanes beside the one `--lane` names.

For scale, on 2026-12-24 the estimate was US$46 for the first development run and US$76 for the test run, with `claude-sonnet-5.6` as an example model. US$32 of each is reading the 600 projects, which is paid once if the model and code don't change. It plans UniLink at its fullest: ten searches for every input, and every pair judged twice. It doesn't count a garbled reply that is asked again, so a call limit can be passed by the few calls one input has left. Nobody has approved a model.

A rehearsal measures nothing, and its report says so. Use another database for it than the paid run's: a run never uses another model's readings, and dropping paid ones means paying again.

## The test set runs once

1. Change prompts on the development side only.
2. When they are final, freeze: `eval_unilink --side test ... --freeze FREEZE.json`. It records the code, the models and their settings, and the lock.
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
