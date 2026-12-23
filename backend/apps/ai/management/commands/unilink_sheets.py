"""Make UniLink's blind rating sheets, and read the answers back (IR-1457).

    # the ten practice items of every kind: one page per rater, plus sheet.json and key.json
    python manage.py unilink_sheets --practice ../docs/evaluation/unilink/practice-v1.json --raters R1,R2,R3 --out DIR
    # a finished run's results, 40 of its hidden-need marks, or the drafted hidden needs
    python manage.py unilink_sheets --items RUN.jsonl --lock LOCK --cache DIR --raters R1,R2,R3 --out DIR
    python manage.py unilink_sheets --marks RUN.jsonl ... ; python manage.py unilink_sheets --needs test ...
    # agreement and time per item, from the files raters send back
    python manage.py unilink_sheets --read DIR ratings-*.json
    # write a person's answers about the hidden needs into the lock; refused ones are replaced
    python manage.py unilink_sheets --read DIR ratings-*.json --apply-needs --lock LOCK --cache DIR

Each page is one file that works offline and sends nothing. Give raters their page only:
key.json says which system made each item. Raters have codes, never names. Calls no model.
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.ai.evaluation import unilink_corpus as corpora
from apps.ai.evaluation import unilink_run as runs
from apps.ai.evaluation import unilink_sheets as sheets
from apps.ai.evaluation.runfile import load_json, write_json
from apps.ai.management.commands.load_unilink_corpus import locked_corpus, outside_repository

#: The ticket's guess, per item.
GUESS_SECONDS = (45, 75)


def read_folder(folder, files) -> tuple[dict, dict, dict]:
    """A sheet, its key and the ratings made on it."""
    sheet, key = load_json(Path(folder) / "sheet.json"), load_json(Path(folder) / "key.json")
    return sheet, key, sheets.read_ratings([load_json(f) for f in files], sheet["sheet_id"], sheets.questions_of(sheet))


class Command(BaseCommand):
    help = "Make UniLink's blind rating sheets, and read the answers back (IR-1457)."

    def add_arguments(self, parser):
        what = parser.add_mutually_exclusive_group(required=True)
        what.add_argument("--practice", metavar="FILE")
        what.add_argument("--items", metavar="RUN")
        what.add_argument("--marks", metavar="RUN")
        what.add_argument("--needs", choices=(corpora.DEVELOPMENT, corpora.TEST))
        what.add_argument("--read", metavar="DIR")
        parser.add_argument("ratings", nargs="*")
        parser.add_argument("--lock")
        parser.add_argument("--cache")
        parser.add_argument("--volunteer-ideas", metavar="FILE")
        parser.add_argument("--raters", default="", help="Codes, such as R1,R2,R3. Never names.")
        parser.add_argument("--out", metavar="DIR", help="A new folder outside the repository.")
        parser.add_argument("--most", default="", metavar="KIND=N,...",
                            help="At most N items of a kind, drawn evenly over the inputs. Never teams.")
        parser.add_argument("--all-marks", action="store_true", help="With --marks: every mark, not 40.")
        parser.add_argument("--apply-needs", action="store_true")

    def handle(self, *args, **options):
        self.options = options
        try:
            if options["read"]:
                return self._read()
            self._write(*self._make())
        except (sheets.SheetError, runs.RunError, corpora.CorpusError) as exc:
            raise CommandError(str(exc)) from None

    def _corpus(self):
        if not (self.options["lock"] and self.options["cache"]):
            raise CommandError("this needs --lock and --cache")
        self.lock = load_json(self.options["lock"])
        return locked_corpus(self.lock, Path(self.options["cache"]))

    def _make(self):
        o = self.options
        if o["practice"]:
            return sheets.practice(load_json(o["practice"]))
        corpus = self._corpus()
        if o["needs"]:
            return sheets.needs_sheet(runs.hidden_inputs(self.lock, corpus, o["needs"]))
        run = runs.RunFile.read(Path(o["items"] or o["marks"]))
        if run.header["pins"]["lock"] != self.lock["digest"]:
            raise CommandError("this run was made under another lock")
        if runs.unfinished(run):
            raise CommandError("the run isn't finished: resume it first")
        side = run.header["pins"]["side"]
        if o["marks"]:
            return sheets.marks_sheet(run, runs.hidden_inputs(self.lock, corpus, side),
                                      None if o["all_marks"] else 40)
        ideas = load_json(o["volunteer_ideas"]) if o["volunteer_ideas"] else ()
        inputs = {i.key: (i.title, i.text) for i in runs.main_inputs(self.lock, corpus, side, ideas)}
        documents = {d.key: (d.title, d.text) for d in (*corpus.projects, *corpus.papers)}
        return sheets.build(run, inputs, documents, most=self._most())

    def _most(self):
        try:
            most = {kind: int(n) for kind, n in (part.split("=") for part in self.options["most"].split(",") if part)}
        except ValueError:
            raise CommandError("--most is KIND=N,...") from None
        if set(most) - set(sheets.RATED):
            raise CommandError(f"--most knows {', '.join(sheets.RATED)}")
        return most

    def _write(self, sheet, key):
        raters = [r for r in self.options["raters"].split(",") if r]
        if not raters or any(not re.fullmatch(r"[A-Z]{1,3}\d{1,2}", r) for r in raters) or len(set(raters)) != len(raters):
            raise CommandError("--raters takes codes such as R1,R2,R3, never names")
        if not self.options["out"]:
            raise CommandError("--out names the new folder")
        out = outside_repository(self.options["out"])
        if (out / "key.json").exists():
            raise CommandError(f"{out} already holds a sheet")
        out.mkdir(parents=True, exist_ok=True)
        write_json(out / "sheet.json", sheet)
        write_json(out / "key.json", key)
        for rater in raters:
            (out / f"{rater}.html").write_text(sheets.page(sheet, rater), encoding="utf-8", newline="\n")
        count = len(sheet["items"])
        kinds = ", ".join(f"{n} {kind}" for kind, n in Counter(i["kind"] for i in sheet["items"]).items())
        low, high = (count * s / 3600 for s in GUESS_SECONDS)
        self.stdout.write(f"{count} items ({kinds}), {low:.1f} to {high:.1f} hours each at the guessed pace -> {out}")

    def _read(self):
        sheet, key, ratings = read_folder(self.options["read"], self.options["ratings"])
        for rater, rows in ratings.items():
            self.stdout.write(f"{rater}: {len(rows)} of {len(sheet['items'])} items")
        for name, row in sheets.agreement(sheet, ratings).items():
            alpha = "–" if row["alpha"] is None else f"{row['alpha']:.2f}"
            self.stdout.write(f"{name:22} alpha {alpha:>5} over {row['items']} items: {row['verdict']}")
        spent = sheets.times(sheet, ratings)
        for kind, row in spent["kinds"].items():
            self.stdout.write(f"{kind:22} {row['median']:.0f} s an item (median of {row['answers']})")
        if spent["mean"] is not None:
            slow = spent["mean"] > 2 * GUESS_SECONDS[1]
            self.stdout.write(f"{spent['mean']:.0f} s an item on average" + (
                ": over twice the guess, so drop to 30 test inputs" if slow else ""))
        for row in sheets.to_discuss(sheet, key, ratings) if sheet["title"] == "Practice" else ():
            self.stdout.write(f"\nTo discuss, {row['kind']}: {row['parts'][-1]['text'][:200]}\n"
                              f"  expected {row['expected']}: {row['why']}\n  given {row['answers']}")
        if sheet["title"] == "Check the marks":
            self._marks(key, ratings)
        if self.options["apply_needs"]:
            self._apply_needs(key, ratings)

    def _marks(self, key, ratings):
        found = sheets.marks_agreement(key, ratings)
        if not found["of"]:
            return
        self.stdout.write(f"people and the model agree on {found['agree']} of {found['of']} marks ({found['share']:.0%})" + (
            "" if found["share"] >= sheets.GOOD_MARKS else ": below 85%, so people mark them all, with --all-marks"))

    def _apply_needs(self, key, ratings):
        if set(entry["kind"] for entry in key["items"].values()) != {sheets.NEED}:
            raise CommandError("--apply-needs reads a sheet made with --needs")
        if len(ratings) != 1:
            raise CommandError("--apply-needs takes one person's file at a time")
        (rater, rows), = ratings.items()
        accepted = {key["items"][ident]["refs"][0]["award"]: row["answer"] == {"real": "yes", "gone": "yes"}
                    for ident, row in rows.items()}
        corpus = self._corpus()
        lock = corpora.apply_need_checks(self.lock, corpus, accepted, rater)
        write_json(Path(self.options["lock"]), lock)
        waiting = sum(not row["checked_by"] for side in lock["inputs"].values() for row in side["hidden"])
        self.stdout.write(f"{sum(accepted.values())} needs accepted, {len(accepted) - sum(accepted.values())} replaced, "
                          f"{waiting} still to check -> {self.options['lock']}")
