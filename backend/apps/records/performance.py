"""
Research performance by college and department, for the System Admin (IR-1388).

Served by `GET /api/v1/records/performance/?year=`. Counts only; it names no
paper and no person.

**Where a paper counts.** A paper has no college of its own, so it counts
toward its owners' departments: a student's through their course, a faculty
owner's through their adviser profile. A paper counts **once per department**
and **once per college**, so two owners from different departments of one
college add one to each department and one to the college; department totals
can therefore add up to more than the number of papers. An owner with no
department on file puts the paper under "No department on file".

**What is counted.** Every paper but drafts (a draft is its creator's alone,
IR-1227) and deleted ones. `year` narrows to the completion year
(`completion.COMPLETION_YEAR`); a paper with none is only in "All years".

- *Published*: `pipeline_status` published. The default ranking.
- *In review*: `pipeline_status` in review.
- *IP* / *commercialization*: the owner's flags, on any counted paper.
- *Median days to publish*: from the paper's first `SUBMITTED` audit event to
  its last `PUBLISHED` one. Papers outside the workflow log (IR-144 has no
  backfill; Import Records never submits) are unmeasured, never zero, and a
  group with fewer than `MIN_MEASURED` measured papers shows no median, as
  Workflow analytics does (IR-626).
"""

from __future__ import annotations

import statistics
from collections import defaultdict
from dataclasses import dataclass, field

from django.db.models import Max, Min

from apps.audit.models import AuditEvent
from core.enums import PipelineStatus

from .completion import with_completion_year
from .models import Record, RecordOwner

#: Fewest measured papers before a group shows a median (Workflow analytics' rule).
MIN_MEASURED = 5
#: The row for papers whose owners have no department on file.
NO_DEPARTMENT = "No department on file"


class PerformanceError(Exception):
    """A query the page can't answer, e.g. a year that is not a year. 400."""


@dataclass
class Tally:
    """One row's counts, over the distinct papers that reach it."""
    papers: set = field(default_factory=set)
    published: set = field(default_factory=set)
    in_review: set = field(default_factory=set)
    ip: set = field(default_factory=set)
    commercialization: set = field(default_factory=set)

    def add(self, paper: "Paper") -> None:
        self.papers.add(paper.id)
        if paper.status == PipelineStatus.PUBLISHED:
            self.published.add(paper.id)
        elif paper.status == PipelineStatus.IN_REVIEW:
            self.in_review.add(paper.id)
        if paper.is_ip:
            self.ip.add(paper.id)
        if paper.for_commercialization:
            self.commercialization.add(paper.id)

    def payload(self, days: dict[int, float]) -> dict:
        measured = [days[pk] for pk in self.published if pk in days]
        return {
            "papers": len(self.papers),
            "published_papers": len(self.published),
            "papers_in_review": len(self.in_review),
            "ip_flagged": len(self.ip),
            "commercialization_flagged": len(self.commercialization),
            "median_days_to_publish": (
                round(statistics.median(measured), 1) if len(measured) >= MIN_MEASURED else None
            ),
            "measured": len(measured),
        }


@dataclass(frozen=True)
class Paper:
    id: int
    status: str
    is_ip: bool
    for_commercialization: bool


def _year(raw) -> int | None:
    if raw in (None, ""):
        return None
    try:
        year = int(raw)
    except (TypeError, ValueError):
        raise PerformanceError("Choose a year, or All years.")
    if not 1900 <= year <= 9999:
        raise PerformanceError("Choose a year, or All years.")
    return year


def _days_to_publish(paper_ids) -> dict[int, float]:
    """`{paper: days}` from its first submission to its last publication, where both are logged."""
    rows = (
        AuditEvent.objects.filter(record_id__in=paper_ids,
                                  event_type__in=(AuditEvent.SUBMITTED, AuditEvent.PUBLISHED))
        .values("record_id", "event_type")
        .annotate(first=Min("created_at"), last=Max("created_at"))
    )
    submitted, published = {}, {}
    for row in rows:
        if row["event_type"] == AuditEvent.SUBMITTED:
            submitted[row["record_id"]] = row["first"]
        else:
            published[row["record_id"]] = row["last"]
    return {
        pk: (published[pk] - submitted[pk]).total_seconds() / 86400
        for pk in published if pk in submitted and published[pk] >= submitted[pk]
    }


def research_performance(query) -> dict:
    year = _year(query.get("year"))
    base = with_completion_year(Record.objects.exclude(pipeline_status=PipelineStatus.DRAFT))
    years = sorted(
        {y for y in base.values_list("completion_year", flat=True) if y is not None}, reverse=True,
    )
    records = base.filter(completion_year=year) if year is not None else base
    papers = {
        row["id"]: Paper(row["id"], row["pipeline_status"], row["is_ip"], row["for_commercialization"])
        for row in records.values("id", "pipeline_status", "is_ip", "for_commercialization")
    }

    colleges: dict[int, dict] = {}
    departments: dict[int, dict] = {}
    college_tally: dict[int, Tally] = defaultdict(Tally)
    department_tally: dict[int, Tally] = defaultdict(Tally)
    no_department = Tally()

    owners = RecordOwner.objects.filter(record_id__in=papers).values(
        "record_id",
        "user__student_profile__course__department_id",
        "user__student_profile__course__department__name",
        "user__student_profile__course__department__college_id",
        "user__student_profile__course__department__college__name",
        "user__adviser_profile__department_id",
        "user__adviser_profile__department__name",
        "user__adviser_profile__department__college_id",
        "user__adviser_profile__department__college__name",
    )
    for owner in owners:
        paper = papers[owner["record_id"]]
        for side in ("student_profile__course", "adviser_profile"):
            department_id = owner[f"user__{side}__department_id"]
            if department_id is not None:
                college_id = owner[f"user__{side}__department__college_id"]
                departments[department_id] = {
                    "id": department_id, "name": owner[f"user__{side}__department__name"],
                    "college": college_id,
                }
                colleges[college_id] = {"id": college_id, "name": owner[f"user__{side}__department__college__name"]}
                department_tally[department_id].add(paper)
                college_tally[college_id].add(paper)
                break
        else:
            no_department.add(paper)

    days = _days_to_publish(list(papers))

    def ranked(rows):
        return sorted(rows, key=lambda row: (-row["published_papers"], row["name"].lower()))

    college_rows = []
    for college_id, college in colleges.items():
        college_rows.append({
            **college, **college_tally[college_id].payload(days),
            "departments": ranked([
                {"id": d["id"], "name": d["name"], **department_tally[d["id"]].payload(days)}
                for d in departments.values() if d["college"] == college_id
            ]),
        })

    return {
        "year": year,
        "years": years,
        "papers": len(papers),
        "colleges": ranked(college_rows),
        "no_department": {"name": NO_DEPARTMENT, **no_department.payload(days)} if no_department.papers else None,
        "min_measured": MIN_MEASURED,
    }
