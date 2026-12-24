"""Retrieval evaluation: recall@10 over a labelled question set (ADR-023).

Run by manual commands, never CI.
"""

from .evidence import (
    EvidenceReport,
    Judgement,
    annotated,
    judge,
    run_curated,
)
from .harness import run, run_both
from .labels import (
    Label,
    Question,
    QuestionSet,
    QuestionSetError,
    load_question_set,
    normalize,
    parse_question_set,
)
from .report import (
    RUN_SCHEMA,
    EvalReport,
    QuestionOutcome,
    RunConfig,
    compare,
    load_run_file,
)
from .techniques import (
    TECHNIQUES,
    ResolvedTechniques,
    Technique,
    TechniqueError,
    parse_override,
    render_registry,
)
from .techniques import resolve as resolve_techniques
from .validation import check_question_set, render_checks

__all__ = [
    "EvalReport",
    "EvidenceReport",
    "Judgement",
    "TECHNIQUES",
    "RUN_SCHEMA",
    "ResolvedTechniques",
    "Technique",
    "TechniqueError",
    "Label",
    "Question",
    "QuestionOutcome",
    "QuestionSet",
    "QuestionSetError",
    "RunConfig",
    "annotated",
    "check_question_set",
    "compare",
    "load_question_set",
    "load_run_file",
    "normalize",
    "parse_question_set",
    "parse_override",
    "render_checks",
    "render_registry",
    "resolve_techniques",
    "judge",
    "run",
    "run_both",
    "run_curated",
]
