"""Blind rating sheets for UniLink's evaluation, and reading them back (IR-1457).

A sheet is a list of items. An item shows its texts and asks its questions, and says
nothing about where it came from. The key file, which raters never see, says which
system's which result each item stands for. When two systems produced the same thing,
raters see it once and the answer counts for both.
"""

from __future__ import annotations

import hashlib
import html
import json
import random
import secrets
import statistics
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence

from . import unilink_run as runs
from .stats import krippendorff_alpha
from .unilink import COVERAGE, FULL, NONE, ONE_PROMPT, PARTIAL, UNILINK, majority

SCHEMA = "rating-sheet-1"
OFFER, GAP, TEAM, MATCH, PAPER = "offer", "gap", "team", "match", "paper"
#: A match UniLink judged and didn't show: no reason to check, so a kind of its own to sample.
JUDGED = "judged"
MARK, NEED = "mark", "need"
#: Teams come before matches: a match shows UniLink's reason, which could sway the plain question.
RATED = (TEAM, GAP, OFFER, PAPER, JUDGED, MATCH)
#: People and the marker must agree this often, or people mark every hidden need.
GOOD_MARKS = 0.85
CHANGED = "changed"
YES_NO = [{"value": "yes", "label": "Yes"}, {"value": "no", "label": "No"}]

QUESTIONS = {
    OFFER: [{"name": "real", "ask": "Does the summary really say the team has or makes this?", "options": YES_NO}],
    GAP: [{"name": "real", "ask": "Does the project really need this, with nothing in the summary to show the team has it?",
           "options": YES_NO},
          {"name": "generic", "ask": "Could the same thing be said of almost any research project?", "options": YES_NO}],
    TEAM: [{"name": "useful", "ask": "Would it be worth these two teams' time to talk about working together?",
            "options": YES_NO}],
    MATCH: [{"name": "coverage", "ask": "How much of the need does the other team's work fill?", "options": [
                {"value": FULL, "label": "All of it: the right thing, scale, place and time"},
                {"value": PARTIAL, "label": "Part of it, or the fit isn't stated"},
                {"value": NONE, "label": "None: only the same topic"}]},
            {"name": "supported", "ask": "Do the two quotes support the reason given?", "options": YES_NO}],
    PAPER: [{"name": "builds_on", "ask": "Could the project build on this paper: continue it, or extend its method, data or result?",
             "options": YES_NO}],
    MARK: [{"name": "named", "ask": "Does any entry in the list name the thing, or something that would plainly supply it?",
            "options": YES_NO}],
    NEED: [{"name": "real", "ask": "Does the project really need this to do its work?", "options": YES_NO},
           {"name": "gone", "ask": "Is every sign of it gone from the shortened summary?", "options": YES_NO}],
}
QUESTIONS[JUDGED] = QUESTIONS[MATCH][:1]
TITLES = {TEAM: "Worth talking?", GAP: "Is it missing?", OFFER: "Is it on offer?", PAPER: "Could it build on this?",
          MATCH: "Does it fill the need?", JUDGED: "Does it fill the need?", MARK: "Is it in the list?", NEED: "Is it hidden?"}


class SheetError(ValueError):
    """These sheets can't be made or read, and why."""


class _Sheet:
    """Collects items, joining the ones that show a rater the same thing."""

    def __init__(self):
        self.items: dict[str, dict] = {}
        self.key: dict[str, dict] = {}
        self._seen: dict[str, str] = {}

    def add(self, kind: str, about: str, parts: Sequence[tuple[str, str]], **ref) -> None:
        shown = [{"heading": heading, "text": text} for heading, text in parts if text]
        same = json.dumps([kind, about, shown])
        ident = self._seen.get(same)
        if ident is None:
            ident = self._seen[same] = secrets.token_hex(5)
            self.items[ident] = {"id": ident, "kind": kind, "parts": shown, "questions": QUESTIONS[kind]}
            self.key[ident] = {"kind": kind, "input": about, "refs": []}
        self.key[ident]["refs"].append(ref)

    def finish(self, title: str, run: str | None = None) -> tuple[dict, dict]:
        # Sorted by the random id, so the file's order says nothing either.
        sheet_id = secrets.token_hex(4)
        items = [self.items[i] for i in sorted(self.items)]
        return ({"schema": SCHEMA, "sheet_id": sheet_id, "title": title, "items": items},
                {"schema": SCHEMA, "sheet_id": sheet_id, "run": run, "items": self.key})


def practice(data: Mapping) -> tuple[dict, dict]:
    """The made-up practice items, with the author's answers kept in the key."""
    sheet = _Sheet()
    projects, papers = ({k: _both(v["title"], v["text"]) for k, v in data[name].items()} for name in ("projects", "papers"))
    for row in data["items"]:
        kind, ours = row["kind"], ("The project", projects[row["project"]])
        parts = {
            OFFER: lambda: [("Possibly on offer", row["thing"])],
            GAP: lambda: [("Possibly missing", row["thing"])],
            TEAM: lambda: [("Another team's project", projects[row["other"]])],
            PAPER: lambda: [("A published paper", papers[row["paper"]])],
            MATCH: lambda: [("What the project needs", row["thing"]), ("Another team's project", projects[row["other"]]),
                            ("Reason given", row["reason"]), ("Quoted from the project", row["input_quote"]),
                            ("Quoted from the other project", row["their_quote"])],
        }[kind]()
        sheet.add(kind, row["project"], [ours, *parts], answer=row["answer"], why=row["why"])
    return sheet.finish("Practice")


def to_discuss(sheet: Mapping, key: Mapping, ratings: Mapping[str, Mapping]) -> list[dict]:
    """The practice items where somebody's answer differs from the author's, for the meeting after."""
    out = []
    for item in sheet["items"]:
        ref = key["items"][item["id"]]["refs"][0]
        theirs = {rater: rows[item["id"]]["answer"] for rater, rows in ratings.items() if item["id"] in rows}
        if any(answer != ref["answer"] for answer in theirs.values()):
            out.append({"kind": item["kind"], "parts": item["parts"], "expected": ref["answer"], "why": ref["why"],
                        "answers": theirs})
    return out


def _both(title: str, text: str) -> str:
    return f"{title}\n\n{text}" if title else text


def build(run: runs.RunFile, inputs: Mapping[str, tuple[str, str]], documents: Mapping[str, tuple[str, str]],
          *, most: Mapping[str, int] | None = None) -> tuple[dict, dict]:
    """The sheet and its key, for a finished run. `most` caps a kind, drawn evenly over inputs.

    Suggested teams are never sampled: Precision@3 needs every one of them.
    """
    if TEAM in (most or {}):
        raise SheetError("suggested teams are never sampled: the main test needs all of them")
    sheet = _Sheet()
    for system, by_input in runs.answers(run).items():
        for about, answer in by_input.items():
            ours = ("The project", _both(*inputs[about]))
            for one in answer["teams"]:
                sheet.add(TEAM, about, [ours, ("Another team's project", _both(*documents[one["key"]]))],
                          system=system, key=one["key"])
            if system in (UNILINK, ONE_PROMPT):
                for i, gap in enumerate(answer["gaps"]):
                    sheet.add(GAP, about, [ours, ("Possibly missing", gap["what"])], system=system, index=i)
            if system != UNILINK:
                continue
            for i, offer in enumerate(answer["offers"]):
                sheet.add(OFFER, about, [ours, ("Possibly on offer", offer["what"])], system=system, index=i)
            for one in answer["papers"]:
                if one["builds_on"]:
                    sheet.add(PAPER, about, [ours, ("A published paper", _both(*documents[one["key"]]))],
                              system=system, key=one["key"])
            shown = {(one["gap"], one["key"]): one for one in answer["teams"]}
            # One item for a project and a gap, however many of its offers were judged.
            for number, project in dict.fromkeys([*shown, *((v["gap"], v["key"]) for v in answer["verdicts"])]):
                if number is None:
                    continue
                gap, one = answer["gaps"][number], shown.get((number, project))
                reason = [("Reason given", one["reason"]), ("Quoted from the project", one["input_quote"]),
                          ("Quoted from the other project", one["their_quote"])] if one else []
                sheet.add(MATCH if one else JUDGED, about, [
                    ours, ("What the project needs", gap["what"]), ("Another team's project", _both(*documents[project])), *reason],
                    system=system, gap=number, key=project)
    _sample(sheet, most or {}, run.header["run_id"])
    return sheet.finish("Rating", run.header["run_id"])


def _sample(sheet: _Sheet, most: Mapping[str, int], seed: str) -> None:
    for kind, limit in most.items():
        by_input = defaultdict(list)
        for ident, entry in sheet.key.items():
            if entry["kind"] == kind:
                content = json.dumps([entry["input"], sheet.items[ident]["parts"]])
                by_input[entry["input"]].append((hashlib.sha256(f"{seed}{content}".encode()).hexdigest(), ident))
        waiting, kept = [sorted(rows) for _, rows in sorted(by_input.items())], []
        while len(kept) < limit and any(waiting):
            for rows in waiting:
                if rows and len(kept) < limit:
                    kept.append(rows.pop(0)[1])
        for rows in waiting:
            for _, ident in rows:
                del sheet.items[ident], sheet.key[ident]


def marks_sheet(run: runs.RunFile, awards: Sequence[runs.HiddenNeed], count: int | None = 40) -> tuple[dict, dict]:
    """`count` of the model's hidden-need marks for two people to repeat, and every one it couldn't make."""
    marks, results, sheet = runs.by_stage(run, runs.MARKS), run.results(), _Sheet()
    unmarked = [key.partition("|")[2] for key in run.failures() if key.startswith(f"{runs.MARKS}|")]
    marks = {name: row["named"] for name, row in marks.items() if row["asked"]}
    needs = {a.key: a.what for a in awards}
    order = sorted(marks, key=lambda name: hashlib.sha256(f"{run.header['run_id']}{name}".encode()).hexdigest())
    for name in [*unmarked, *order[:count]]:
        which, _, award = name.partition("|")
        sheet.add(MARK, award, [("The thing", needs[award]),
                                ("The list", "\n".join(runs.listed(results, award, which)) or "(empty)")],
                  mark=name, named=marks.get(name))
    return sheet.finish("Check the marks", run.header["run_id"])


def marks_agreement(key: Mapping, ratings: Mapping[str, Mapping]) -> dict:
    """How often a person gave the model's answer, over every person and mark they both gave."""
    pairs = [(row["answer"]["named"] == "yes") == ref["named"]
             for rows in ratings.values() for ident, row in rows.items() for ref in key["items"][ident]["refs"]
             if ref["named"] is not None]
    if len(ratings) < 2:
        raise SheetError("checking the marks takes two people")
    return {"agree": sum(pairs), "of": len(pairs), "share": sum(pairs) / len(pairs) if pairs else None}


def marks_by_hand(key: Mapping, ratings: Mapping[str, Mapping], run: runs.RunFile) -> tuple[dict[str, bool], str]:
    """People's marks to score with, and a line for the report.

    With good agreement they fill in only what the model couldn't mark. Below 85% they
    replace the model's, and then the sheet has to hold every mark. A tie isn't a yes.
    """
    if key["run"] != run.header["run_id"]:
        raise SheetError("this sheet was made for another run")
    if any(len(rows) < len(key["items"]) for rows in ratings.values()):
        raise SheetError("some marks are still unanswered")
    found, theirs = marks_agreement(key, ratings), {}
    for ident, entry in key["items"].items():
        named = majority(rows[ident]["answer"]["named"] for rows in ratings.values()) == "yes"
        theirs |= {ref["mark"]: (named, ref["named"]) for ref in entry["refs"]}
    says = f"People repeated {found['of']} of the model's hidden-need marks and agreed on {found['agree']}."
    if found["share"] is None or found["share"] >= GOOD_MARKS:
        return {mark: named for mark, (named, model) in theirs.items() if model is None}, says
    asked = {name for name, row in runs.by_stage(run, runs.MARKS).items() if row["asked"]}
    if asked - set(theirs):
        raise SheetError(f"{says} That is below 85%, so people mark them all: make the sheet again with --all-marks")
    return {mark: named for mark, (named, _) in theirs.items()}, f"{says} That is below 85%, so theirs are used."


def needs_sheet(awards: Sequence[runs.HiddenNeed]) -> tuple[dict, dict]:
    """Every drafted hidden need, for a person to accept or refuse before any run."""
    sheet = _Sheet()
    for a in awards:
        sheet.add(NEED, a.key, [("The project", _both(a.whole.title, a.whole.text)), ("The need", a.what),
                                ("The shortened summary", a.without.text)], award=a.key)
    return sheet.finish("Check the hidden needs")


# ── the page ─────────────────────────────────────────────────────────────────

def for_rater(sheet: Mapping, rater: str) -> dict:
    """The sheet in this rater's own order: kind by kind, and one project's items together."""
    items = list(sheet["items"])
    chance = random.Random(f"{sheet['sheet_id']}|{rater}")
    chance.shuffle(items)
    project = {item["id"]: item["parts"][0]["text"] for item in items}
    place = {text: i for i, text in enumerate(dict.fromkeys(project.values()))}
    kinds = [*RATED, MARK, NEED]
    items.sort(key=lambda item: (kinds.index(item["kind"]), place[project[item["id"]]]))
    return {**sheet, "rater": rater, "items": items}


def page(sheet: Mapping, rater: str) -> str:
    """One self-contained page. It loads and sends nothing; answers stay in the browser until saved."""
    data = json.dumps(for_rater(sheet, rater), ensure_ascii=False).replace("<", "\\u003c")
    titles = json.dumps(TITLES)
    return _PAGE.replace("__TITLE__", html.escape(f"{sheet['title']} · {rater}")).replace(
        "__TITLES__", titles).replace("__DATA__", data)


_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>__TITLE__</title>
<style>
:root { color-scheme: light dark; --line: #8886; --soft: #8881; --accent: #0b5cad; }
@media (prefers-color-scheme: dark) { :root { --accent: #7ab8ff; } }
* { box-sizing: border-box; }
body { margin: 0; font: 1rem/1.6 ui-sans-serif, sans-serif; }
header { position: sticky; top: 0; background: Canvas; border-bottom: 1px solid var(--line); padding: .6rem 1rem; display: flex; gap: 1rem; align-items: center; flex-wrap: wrap; }
header h1 { font-size: 1.05rem; margin: 0; flex: 1 1 12rem; }
progress { width: 10rem; accent-color: var(--accent); }
main { max-width: 74rem; margin: 0 auto; padding: 1rem; }
.texts { display: grid; gap: 1rem; grid-template-columns: repeat(auto-fit, minmax(20rem, 1fr)); }
section { background: var(--soft); border-radius: .4rem; padding: .8rem 1rem; }
section h2 { font-size: .9rem; margin: 0 0 .4rem; }
section p { margin: 0; white-space: pre-wrap; overflow-wrap: anywhere; }
fieldset { border: 1px solid var(--line); border-radius: .4rem; margin: 1rem 0; padding: .6rem 1rem 1rem; }
legend { font-weight: 600; padding: 0 .3rem; }
label { display: block; padding: .35rem 0; cursor: pointer; }
textarea { width: 100%; font: inherit; }
button { font: inherit; padding: .5rem 1rem; border: 1px solid var(--accent); border-radius: .4rem; background: Canvas; color: var(--accent); cursor: pointer; }
button:disabled { opacity: .5; cursor: default; }
button.next { background: var(--accent); color: Canvas; }
:focus-visible { outline: 3px solid var(--accent); outline-offset: 2px; }
nav { display: flex; gap: .6rem; flex-wrap: wrap; }
.warn { font-weight: 600; min-height: 1.6em; }
</style>
</head>
<body>
<header><h1 id="title" tabindex="-1"></h1><span id="count"></span><progress id="bar" aria-label="Items answered"></progress><button id="pause" type="button">Pause</button></header>
<main>
<div id="item"></div>
<p class="warn" id="warn" role="status"></p>
<nav><button id="back" type="button">Back</button><button id="next" class="next" type="button">Next</button><button id="save" type="button">Save my answers to a file</button></nav>
</main>
<script>
"use strict";
const sheet = __DATA__, titles = __TITLES__;
const store = "ratings:" + sheet.sheet_id + ":" + sheet.rater;
const $ = id => document.getElementById(id);
let state = { at: 0, answers: {} };
try { state = JSON.parse(localStorage.getItem(store)) || state; } catch (e) { /* private window */ }
let since = performance.now(), paused = false;
const now = () => sheet.items[state.at];
const entry = item => state.answers[item.id] || (state.answers[item.id] = { answer: {}, seconds: 0, note: "" });
const complete = item => { const e = state.answers[item.id]; return !!e && item.questions.every(q => e.answer[q.name]); };
function tick() { since = document.hidden ? performance.now() : flush(); }
function flush() { if (!paused && !complete(now())) entry(now()).seconds += (performance.now() - since) / 1000; return performance.now(); }
function keep() { try { localStorage.setItem(store, JSON.stringify(state)); } catch (e) { $("warn").textContent = "This browser isn't keeping your answers. Save to a file before you close it."; } }
function make(tag, text) { const n = document.createElement(tag); if (text !== undefined) n.textContent = text; return n; }
function progress() {
  const done = sheet.items.filter(complete).length;
  $("bar").max = sheet.items.length; $("bar").value = done;
  $("count").textContent = "Item " + (state.at + 1) + " of " + sheet.items.length + ", " + done + " answered";
}
function draw() {
  const item = now(), box = $("item"); box.replaceChildren();
  $("title").textContent = titles[item.kind];
  const texts = make("div"); texts.className = "texts";
  for (const part of item.parts) { const s = make("section"); s.append(make("h2", part.heading), make("p", part.text)); texts.append(s); }
  box.append(texts);
  for (const q of item.questions) {
    const f = make("fieldset"); f.append(make("legend", q.ask));
    for (const o of q.options) {
      const l = make("label"), r = make("input");
      r.type = "radio"; r.name = q.name; r.value = o.value; r.checked = entry(item).answer[q.name] === o.value;
      r.addEventListener("change", () => { tick(); entry(item).answer[q.name] = o.value; $("warn").textContent = ""; keep(); progress(); });
      l.append(r, " " + o.label); f.append(l);
    }
    box.append(f);
  }
  const l = make("label", "Note (optional)"), n = make("textarea");
  n.rows = 2; n.value = entry(item).note; n.addEventListener("input", () => { entry(item).note = n.value; keep(); });
  l.append(n); box.append(l);
  $("back").disabled = state.at === 0;
  $("next").textContent = state.at === sheet.items.length - 1 ? "Finish" : "Next";
  progress();
}
function go(step) { tick(); keep(); state.at = Math.min(sheet.items.length - 1, Math.max(0, state.at + step)); $("warn").textContent = ""; draw(); keep(); scrollTo(0, 0); $("title").focus(); }
$("back").addEventListener("click", () => go(-1));
$("next").addEventListener("click", () => {
  if (!complete(now())) { $("warn").textContent = "Answer every question first."; return; }
  if (state.at < sheet.items.length - 1) return go(1);
  const open = sheet.items.findIndex(i => !complete(i));
  if (open >= 0) { state.at = open; draw(); $("warn").textContent = "This one is still open."; } else { $("warn").textContent = "All done. Save your answers to a file and send it back."; }
});
$("pause").addEventListener("click", () => { tick(); paused = !paused; $("item").hidden = paused; $("pause").textContent = paused ? "Continue" : "Pause"; keep(); });
document.addEventListener("visibilitychange", () => { since = document.hidden ? flush() : performance.now(); keep(); });
$("save").addEventListener("click", () => {
  tick(); keep();
  const answers = sheet.items.filter(complete).map(i => ({ item: i.id, answer: state.answers[i.id].answer, seconds: Math.round(state.answers[i.id].seconds * 10) / 10, note: state.answers[i.id].note }));
  const a = make("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify({ schema: sheet.schema, sheet_id: sheet.sheet_id, rater: sheet.rater, answers }, null, 1)], { type: "application/json" }));
  a.download = "ratings-" + sheet.sheet_id + "-" + sheet.rater + ".json"; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
});
draw();
</script>
</body>
</html>
"""


# ── reading the answers ──────────────────────────────────────────────────────

def read_ratings(files: Iterable[Mapping], sheet_id: str, questions: Mapping[str, Sequence[Mapping]]) -> dict:
    """`{rater: {item: {"answer", "seconds"}}}`, refusing another sheet's file or an unknown answer."""
    out: dict[str, dict] = {}
    for file in files:
        rater = file.get("rater")
        if file.get("sheet_id") != sheet_id:
            raise SheetError(f"{rater}'s file answers another sheet")
        if rater in out:
            raise SheetError(f"two files from {rater}")
        rows = {}
        for row in file["answers"]:
            asked = questions.get(row["item"])
            if asked is None:
                raise SheetError(f"{rater} answered an item that isn't on the sheet: {row['item']}")
            for q in asked:
                if row["answer"].get(q["name"]) not in {o["value"] for o in q["options"]}:
                    raise SheetError(f"{rater}, item {row['item']}: no valid answer to {q['name']}")
            rows[row["item"]] = {"answer": row["answer"], "seconds": float(row["seconds"])}
        out[rater] = rows
    return out


def questions_of(sheet: Mapping) -> dict[str, list]:
    return {item["id"]: item["questions"] for item in sheet["items"]}


def agreement(sheet: Mapping, ratings: Mapping[str, Mapping]) -> dict:
    """Krippendorff's alpha for each kind and question, and what to do about it."""
    out = {}
    for kind in dict.fromkeys(item["kind"] for item in sheet["items"]):
        for question in QUESTIONS[kind]:
            name = question["name"]
            units = [[rows[item["id"]]["answer"][name] for rows in ratings.values()
                      if item["id"] in rows and name in rows[item["id"]]["answer"]]
                     for item in sheet["items"] if item["kind"] == kind]
            alpha = krippendorff_alpha(units, order=COVERAGE if name == "coverage" else ())
            out[f"{kind}: {name}"] = {
                "alpha": alpha, "items": sum(len(unit) > 1 for unit in units),
                "verdict": "not enough answers" if alpha is None else "rewrite the guide and practise again"
                if alpha < 0.4 else "below the aim of 0.6" if alpha < 0.6 else "good"}
    return out


def times(sheet: Mapping, ratings: Mapping[str, Mapping]) -> dict:
    """Seconds an item takes, by kind, and the hours the whole sheet means for one rater."""
    kinds = {item["id"]: item["kind"] for item in sheet["items"]}
    spent = defaultdict(list)
    for rows in ratings.values():
        for ident, row in rows.items():
            spent[kinds[ident]].append(row["seconds"])
    everything = [s for rows in spent.values() for s in rows]
    return {"kinds": {kind: {"median": statistics.median(rows), "mean": statistics.fmean(rows), "answers": len(rows)}
                      for kind, rows in spent.items()},
            "mean": statistics.fmean(everything) if everything else None}


def results(key: Mapping, sheet: Mapping, ratings: Mapping[str, Mapping], run: runs.RunFile) -> dict:
    """The people's part of what `unilink.assess` takes: majority answers, by system and input."""
    if UNILINK not in run.header["pins"]["systems"]:
        raise SheetError("this run has no UniLink answers, so there is nothing to compare")
    if key["run"] != run.header["run_id"]:
        raise SheetError("this sheet was made for another run")
    if len(ratings) < 3:
        raise SheetError(f"the plan needs three raters, not {len(ratings)}")
    missing = [f"{rater}: {len(sheet['items']) - len(rows)}" for rater, rows in ratings.items()
               if len(rows) < len(sheet["items"])]
    if missing:
        raise SheetError(f"items still unanswered ({', '.join(missing)})")

    def says(ident, name, value="yes"):
        return majority(rows[ident]["answer"][name] for rows in ratings.values()) == value

    answers = runs.answers(run)
    teams = {system: {about: [] for about in rows} for system, rows in answers.items()}
    gaps = {system: {about: [] for about in answers[system]} for system in (UNILINK, ONE_PROMPT) if system in answers}
    offers, reasons, papers = defaultdict(list), defaultdict(list), defaultdict(list)
    verdicts, people = {}, {rater: {} for rater in ratings}
    ours = answers[UNILINK]
    for ident, entry in key["items"].items():
        kind, about = entry["kind"], entry["input"]
        for ref in entry["refs"]:
            if kind == TEAM:
                teams[ref["system"]][about].append(says(ident, "useful"))
            elif kind == GAP:
                gaps[ref["system"]][about].append({"real": says(ident, "real"), "generic": says(ident, "generic")})
            elif kind == OFFER:
                offers[about].append(says(ident, "real"))
            elif kind == PAPER:
                papers[about].append(says(ident, "builds_on"))
            elif kind in (MATCH, JUDGED):
                if kind == MATCH:
                    reasons[about].append(says(ident, "supported"))
                given = [v["coverage"] for v in ours[about]["verdicts"] if (v["gap"], v["key"]) == (ref["gap"], ref["key"])]
                if not given:
                    continue
                pair = f"{about}|{ref['gap']}|{ref['key']}"
                # People rate the project against the need, so its best offer stands for it.
                verdicts[pair] = max(given, key=COVERAGE.index)
                for rater, rows in ratings.items():
                    people[rater][pair] = rows[ident]["answer"]["coverage"]
    out = {"teams": teams, "offers": dict(offers), "reasons": dict(reasons), "gaps": gaps,
           "papers": {"rated": dict(papers)}}
    if verdicts:
        changed = defaultdict(bool)
        for about, row in runs.by_stage(run, runs.REPEAT).items():
            for v in row["verdicts"]:
                changed[f"{about}|{v['gap']}|{v['key']}"] |= v["again"] != v["coverage"]
        # A pair counts as changed when the judge changed its mind about any of its offers.
        out["judge"] = {"verdicts": verdicts, "raters": people, "repeats": {
            pair: CHANGED if changed[pair] else verdicts[pair] for pair in verdicts if pair in changed}}
    return out
