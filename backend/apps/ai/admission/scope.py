"""What a provider attempt needs to know about the work around it, in three context
variables so no port grows a parameter: workload (the lane), run (per-run caps and
denials) and attempt (`mark_sent`, `report_usage`).

A generator body runs in its caller's context, and under ASGI each step may run on
another thread, so never wrap its yields in `with`: use `stepwise`.
"""

from __future__ import annotations

import functools
import uuid
from contextlib import ExitStack, contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Callable, ContextManager, Iterator, Optional

if TYPE_CHECKING:
    from .limits import Ceiling

_workload: ContextVar[Optional[str]] = ContextVar("admission_workload", default=None)
_run: ContextVar[Optional["RunScope"]] = ContextVar("admission_run", default=None)
_attempt: ContextVar[Optional["AttemptUsage"]] = ContextVar("admission_attempt", default=None)
_send_guard: ContextVar[Optional[Callable]] = ContextVar("provider_send_guard", default=None)
_usage_observer: ContextVar[Optional[list]] = ContextVar("provider_usage_observer", default=None)
_answer_allowance: ContextVar[Optional["AnswerAllowance"]] = ContextVar("provider_answer_allowance", default=None)
_work_item: ContextVar[Optional[str]] = ContextVar("provider_work_item", default=None)


def _never() -> bool:
    return False


@dataclass
class RunScope:
    key: str
    ceiling: Optional["Ceiling"] = None
    #: Reason codes, in the order they were met.
    denials: list = field(default_factory=list)
    # Once the run's owner stops it, no new attempt starts; one already sent finishes
    # and is charged.
    halted: Callable[[], bool] = _never


@dataclass
class AttemptUsage:
    sent: bool = False
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    model: Optional[str] = None
    cost_usd: Optional[float] = None

    @property
    def reported(self) -> bool:
        return self.input_tokens is not None and self.output_tokens is not None


@contextmanager
def workload(lane: str) -> Iterator[None]:
    token = _workload.set(lane)
    try:
        yield
    finally:
        _workload.reset(token)


def charged_to(lane: str):
    """Decorate a plain (not generator) function to run as ``lane``'s work."""

    def decorate(function):
        @functools.wraps(function)
        def wrapper(*args, **kwargs):
            with workload(lane):
                return function(*args, **kwargs)

        return wrapper

    return decorate


def lane_for(default: str) -> str:
    """The named workload, or ``default`` (the provider's own lane)."""
    return _workload.get() or default


def new_run(key: Optional[str] = None, *, ceiling: Optional["Ceiling"] = None) -> RunScope:
    return RunScope(key or f"req:{uuid.uuid4().hex}", ceiling=ceiling)


@contextmanager
def run(scope: Optional[RunScope] = None) -> Iterator[RunScope]:
    """Open `scope` unless a run is already open: an outer run keeps its key. Pass the
    same `RunScope` to every step so denials accumulate.
    """
    current = _run.get()
    if current is not None:
        yield current
        return
    scope = scope or new_run()
    token = _run.set(scope)
    try:
        yield scope
    finally:
        _run.reset(token)


def current_run() -> Optional[RunScope]:
    return _run.get()


@contextmanager
def work_item(key: str) -> Iterator[None]:
    """Attribute a sub-operation while retaining the encompassing run's ceiling."""
    token = _work_item.set(key)
    try:
        yield
    finally:
        _work_item.reset(token)


def current_work_item() -> Optional[str]:
    return _work_item.get()


def note_denial(reason: str) -> None:
    scope = _run.get()
    if scope is not None:
        scope.denials.append(reason)


@contextmanager
def attempt_usage(usage: AttemptUsage) -> Iterator[AttemptUsage]:
    token = _attempt.set(usage)
    try:
        yield usage
    finally:
        _attempt.reset(token)


@contextmanager
def before_send(guard: Callable) -> Iterator[None]:
    """A workload's permission/context check immediately before each transport.

    Nested guards all run, outermost first: an inner one never shadows another.
    """
    outer = _send_guard.get()

    def chained(model):
        outer(model)
        guard(model)

    token = _send_guard.set(guard if outer is None else chained)
    try:
        yield
    finally:
        _send_guard.reset(token)


@contextmanager
def observe_usage() -> Iterator[list[AttemptUsage]]:
    """Observe current-call response metadata independently of ledger settlement."""
    reports = []
    token = _usage_observer.set(reports)
    try:
        yield reports
    finally:
        _usage_observer.reset(token)


def mark_sent(*, model: Optional[str] = None) -> None:
    """Called just before handing a request to the transport; an attempt ending earlier
    is released, not charged.
    """
    run = _run.get()
    if run is not None and run.halted():
        from . import errors

        note_denial(errors.RUN_CANCELLED)
        raise errors.AdmissionDenied(errors.RUN_CANCELLED)
    guard = _send_guard.get()
    if guard is not None:
        guard(model)
    usage = _attempt.get()
    if usage is not None:
        usage.sent = True


def report_usage(
    *,
    input_tokens: Optional[int] = None,
    output_tokens: Optional[int] = None,
    model: Optional[str] = None,
    cost_usd: Optional[float] = None,
) -> None:
    """Vendor-reported usage; anything None is charged at its reservation."""
    observer = _usage_observer.get()
    if observer is not None:
        observer.append(AttemptUsage(
            input_tokens=input_tokens, output_tokens=output_tokens,
            model=model, cost_usd=cost_usd,
        ))
    usage = _attempt.get()
    if usage is None:
        return
    if input_tokens is not None:
        usage.input_tokens = int(input_tokens)
    if output_tokens is not None:
        usage.output_tokens = int(output_tokens)
    if model:
        usage.model = str(model)
    if cost_usd is not None:
        usage.cost_usd = float(cost_usd)


def stepwise(events: Iterator, *scopes: Callable[[], ContextManager]):
    """``events``, with ``scopes`` entered around every step and the close.

    Forwards the generator's return value, so ``yield from stepwise(...)``
    reads like ``yield from events``.
    """

    def entered() -> ExitStack:
        stack = ExitStack()
        for scope in scopes:
            stack.enter_context(scope())
        return stack

    while True:
        with entered():
            try:
                item = next(events)
            except StopIteration as stop:
                return stop.value
        try:
            yield item
        except GeneratorExit:
            close = getattr(events, "close", None)
            if close is not None:
                with entered():
                    close()
            raise


@dataclass(frozen=True)
class AnswerAllowance:
    # Admission input units are UTF-8 bytes plus framing, not tokenizer estimates.
    input_tokens: int
    attempts: int


@contextmanager
def answer_allowance(*, tokens: int, attempts: int):
    """Protect final answer/repair capacity while research is being admitted.

    ``tokens`` is the total conservative admission input allowance across
    these attempts (bytes plus framing); callers must size prompts to fit it.
    Output uses the configured physical completion cap for each attempt.
    The surrounding run scope supplies the shared key across workers.
    """
    if tokens <= 0 or attempts <= 0:
        raise ValueError("answer allowance must be positive")
    token = _answer_allowance.set(AnswerAllowance(tokens, attempts))
    try:
        yield
    finally:
        _answer_allowance.reset(token)


def current_answer_allowance() -> Optional[AnswerAllowance]:
    return _answer_allowance.get()
