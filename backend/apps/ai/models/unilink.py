"""UniLink's tables: what a Proposal needs, what others offer, and the matches (IR-1453).

ADR-081 and ADR-082, both Proposed. Tables only: IR-1454 writes submissions,
notices and removal, IR-1455 the profiles, IR-1456 the matches and paper links.
"""

import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone
from pgvector.django import HnswIndex, VectorField

from .embedding_space import VECTOR_COLUMN_DIMENSIONS


def _exactly_one(*names: str) -> Q:
    """Exactly one of these foreign keys is set."""
    options = Q()
    for chosen in names:
        options |= Q(**{f"{name}__isnull": name != chosen for name in names})
    return options


class StepState(models.TextChoices):
    QUEUED = "queued", "Queued"
    RUNNING = "running", "Running"
    DONE = "done", "Done"
    FAILED = "failed", "Failed"


class UniLinkSubmission(models.Model):
    """One idea or Proposal a person asked UniLink about. Its owner's alone (ADR-082 §5)."""

    class Kind(models.TextChoices):
        TEXT = "text", "Typed text"
        PROPOSAL = "proposal", "The owner's own Proposal"

    class State(models.TextChoices):
        QUEUED = "queued", "Queued"
        EXTRACTING = "extracting", "Reading and finding gaps"
        #: The gaps are ready to show; the matches are not.
        MATCHING = "matching", "Finding matches"
        DONE = "done", "Done"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="unilink_submissions"
    )
    kind = models.CharField(max_length=10, choices=Kind.choices)
    #: Set for a Proposal only. Its title and abstract are read from the Record, never copied here.
    proposal = models.ForeignKey(
        "records.Record", on_delete=models.CASCADE, null=True, blank=True, related_name="unilink_submissions"
    )
    title = models.CharField(max_length=500, blank=True)
    text = models.TextField(blank=True)
    keywords = models.CharField(max_length=500, blank=True, default="")
    #: What the team says it has for others, and what it needs. Read with the text.
    have = models.TextField(blank=True, default="")
    need = models.TextField(blank=True, default="")
    #: Names, as typed. For the owner's page only: `submissions.typed_words` leaves them out.
    proponents = models.CharField(max_length=1000, blank=True, default="")
    adviser = models.CharField(max_length=250, blank=True, default="")
    state = models.CharField(max_length=10, choices=State.choices, default=State.QUEUED)
    #: A code saying why it failed.
    reason = models.CharField(max_length=60, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(Q(kind="text", proposal__isnull=True) & ~Q(text=""))
                | Q(kind="proposal", proposal__isnull=False, title="", text=""),
                name="unilink_submission_text_or_proposal",
            ),
            models.CheckConstraint(
                condition=~Q(state="failed") | ~Q(reason=""), name="unilink_submission_failed_has_reason"
            ),
        ]
        indexes = [
            models.Index(fields=["owner", "-created_at"], name="unilink_submission_owner"),
            # For ending runs whose worker died.
            models.Index(
                fields=["updated_at"], name="unilink_submission_open",
                condition=Q(state__in=["queued", "extracting", "matching"]),
            ),
        ]


class WorkProfile(models.Model):
    """What the AI read in one version of one text.

    The subject can't change after insert (trigger, `ai/0054`), because whether
    an item may have a vector depends on it.
    """

    submission = models.ForeignKey(
        UniLinkSubmission, on_delete=models.CASCADE, null=True, blank=True, related_name="profiles"
    )
    proposal = models.ForeignKey(
        "records.Record", on_delete=models.CASCADE, null=True, blank=True, related_name="proposal_profiles"
    )
    paper = models.ForeignKey(
        "records.Record", on_delete=models.CASCADE, null=True, blank=True, related_name="paper_profiles"
    )
    #: SHA-256 of the exact text read.
    text_hash = models.CharField(max_length=64)
    problem = models.TextField(blank=True, help_text="The problem without the field's jargon")
    model_name = models.CharField(max_length=100, blank=True)
    prompt_version = models.CharField(max_length=40, blank=True)
    state = models.CharField(max_length=10, choices=StepState.choices, default=StepState.QUEUED)
    reason = models.CharField(max_length=60, blank=True)
    #: Tokens and cost, by step.
    usage = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=_exactly_one("submission", "proposal", "paper"), name="workprofile_one_subject"
            ),
            *(
                models.UniqueConstraint(
                    fields=[subject, "text_hash"], condition=Q(**{f"{subject}__isnull": False}),
                    name=f"workprofile_unique_{subject}_text",
                )
                for subject in ("submission", "proposal", "paper")
            ),
            models.CheckConstraint(
                condition=~Q(state="failed") | ~Q(reason=""), name="workprofile_failed_has_reason"
            ),
        ]


class ProfileItem(models.Model):
    """One offer, need or open end."""

    class Kind(models.TextChoices):
        OFFER = "offer", "Offer"
        NEED = "need", "Need"
        OPEN_END = "open_end", "Open end"

    class Type(models.TextChoices):
        DATA = "data", "Data"
        EQUIPMENT = "equipment", "Equipment"
        METHOD = "method", "Method"
        EXPERTISE = "expertise", "Expertise"
        ACCESS = "access", "Access"
        SOFTWARE = "software", "Software"
        CHANNEL = "channel", "Channel"

    class Importance(models.TextChoices):
        CRITICAL = "critical", "Critical"
        HELPFUL = "helpful", "Helpful"

    class FoundBy(models.TextChoices):
        STATED = "stated", "The text says so"
        IMPLIED = "implied", "The plan requires it"
        LIKELY = "likely", "A likely offer the text doesn't state"
        SIMILAR = "similar", "Similar projects usually need it"
        GENERAL = "general", "Most projects need it"

    class Section(models.TextChoices):
        MAIN = "main", "Main results"
        MORE = "more", "More to consider"

    profile = models.ForeignKey(WorkProfile, on_delete=models.CASCADE, related_name="items")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    #: Blank only for a general need, such as "someone to keep it running".
    type = models.CharField(max_length=12, choices=Type.choices, blank=True)
    text = models.TextField()
    quote = models.TextField(blank=True)
    plain = models.TextField(blank=True, help_text="The same thing without jargon")
    question = models.TextField(blank=True, help_text="A need asked as one question to the author")
    #: Used to search and never shown as a finding (ADR-082 §12).
    ideal_offer = models.TextField(blank=True)
    importance = models.CharField(max_length=10, choices=Importance.choices, blank=True)
    found_by = models.CharField(max_length=10, choices=FoundBy.choices)
    section = models.CharField(max_length=5, choices=Section.choices)
    #: Ids of the similar projects that back it.
    seen_in = models.JSONField(default=list, blank=True)
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "id"]
        constraints = [
            models.CheckConstraint(
                condition=~Q(section="main") | ~Q(quote=""), name="profileitem_main_has_quote"
            ),
            # Guesses belong in "More to consider" (ADR-082 §4).
            models.CheckConstraint(
                condition=~Q(section="main") | Q(found_by__in=["stated", "implied"]),
                name="profileitem_main_is_not_a_guess",
            ),
            models.CheckConstraint(
                condition=Q(type__in=["data", "equipment", "method", "expertise", "access", "software", "channel"])
                | Q(type="", found_by="general"),
                name="profileitem_type_in_closed_list",
            ),
        ]
        indexes = [models.Index(fields=["profile", "kind"], name="profileitem_profile_kind")]


class ProfileItemEmbedding(models.Model):
    """An item's vector, for an open Proposal or a published paper only.

    A trigger (`ai/0054`) refuses one for a private submission (ADR-082 §6).
    """

    item = models.ForeignKey(ProfileItem, on_delete=models.CASCADE, related_name="embeddings")
    space = models.ForeignKey(
        "ai.EmbeddingSpace", on_delete=models.CASCADE, related_name="profile_item_embeddings"
    )
    embedding = VectorField(dimensions=VECTOR_COLUMN_DIMENSIONS)
    #: SHA-256 of the text that was embedded.
    source_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["item", "space"], name="unique_profileitem_embedding_per_space"),
        ]
        indexes = [
            HnswIndex(
                name="profileitem_embedding_hnsw_idx", fields=["embedding"], m=16, ef_construction=64,
                opclasses=["vector_cosine_ops"],
            ),
        ]


class MatchRun(models.Model):
    """One search for matches, for a submission or for a Proposal that just opened."""

    #: The needs and offers searched with.
    profile = models.ForeignKey(WorkProfile, on_delete=models.CASCADE, related_name="runs")
    #: Who asked. Empty when a Proposal opening started the run.
    submission = models.ForeignKey(
        UniLinkSubmission, on_delete=models.CASCADE, null=True, blank=True, related_name="runs"
    )
    settings = models.JSONField(default=dict, blank=True)
    state = models.CharField(max_length=10, choices=StepState.choices, default=StepState.QUEUED)
    reason = models.CharField(max_length=60, blank=True)
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)
    cost_usd = models.DecimalField(max_digits=10, decimal_places=6, default=0)
    #: Milliseconds, by step.
    step_ms = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=~Q(state="failed") | ~Q(reason=""), name="matchrun_failed_has_reason"
            ),
        ]


class Match(models.Model):
    """One Proposal suggested by a run."""

    run = models.ForeignKey(MatchRun, on_delete=models.CASCADE, related_name="matches")
    proposal = models.ForeignKey("records.Record", on_delete=models.CASCADE, related_name="unilink_matches")
    rank = models.PositiveSmallIntegerField()
    other_field = models.BooleanField(default=False, help_text="It comes from another field")

    class Meta:
        ordering = ["rank"]
        constraints = [
            models.UniqueConstraint(fields=["run", "rank"], name="unique_match_rank_per_run"),
            models.UniqueConstraint(fields=["run", "proposal"], name="unique_match_proposal_per_run"),
            models.CheckConstraint(condition=Q(rank__gte=1), name="match_rank_from_one"),
        ]


class MatchPair(models.Model):
    """One need and one offer inside a match. Deleting either item deletes the pair."""

    class Verdict(models.TextChoices):
        FULL = "full", "Full"
        PARTIAL = "partial", "Partial"

    class Direction(models.TextChoices):
        THEY_OFFER = "they_offer", "The matched Proposal offers what this one needs"
        THEY_NEED = "they_need", "The matched Proposal needs what this one offers"

    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name="pairs")
    need = models.ForeignKey(ProfileItem, on_delete=models.CASCADE, related_name="pairs_as_need")
    offer = models.ForeignKey(ProfileItem, on_delete=models.CASCADE, related_name="pairs_as_offer")
    direction = models.CharField(max_length=10, choices=Direction.choices)
    verdict = models.CharField(max_length=7, choices=Verdict.choices)
    #: Every verdict given, in order, with the offer order each judge call saw.
    judgements = models.JSONField(default=list, blank=True)
    need_quote = models.TextField()
    offer_quote = models.TextField()
    reason = models.TextField(blank=True)
    concern = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["match", "need", "offer"], name="unique_pair_per_match"),
            models.CheckConstraint(
                condition=~Q(need_quote="") & ~Q(offer_quote=""), name="matchpair_has_both_quotes"
            ),
        ]


class PairNotice(models.Model):
    """Two Proposals whose teams have been told about each other, once and never again.

    `first` is always the lower id, so either order is the same row, and two
    Proposals opening at once can't both insert it. Write it in the transaction
    that writes the notices.
    """

    first = models.ForeignKey("records.Record", on_delete=models.CASCADE, related_name="pair_notices_as_first")
    second = models.ForeignKey("records.Record", on_delete=models.CASCADE, related_name="pair_notices_as_second")
    told_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["first", "second"], name="unique_pair_notice"),
            models.CheckConstraint(condition=Q(first__lt=models.F("second")), name="pairnotice_lower_id_first"),
        ]


class PaperLink(models.Model):
    """A published paper a Proposal or submission could build on, or that is related.

    Never `Record.derived_from`, which links a paper to the Proposal it grew from.
    """

    class Label(models.TextChoices):
        BUILDS_ON = "builds_on", "Could build on"
        RELATED = "related", "Related"

    submission = models.ForeignKey(
        UniLinkSubmission, on_delete=models.CASCADE, null=True, blank=True, related_name="paper_links"
    )
    proposal = models.ForeignKey(
        "records.Record", on_delete=models.CASCADE, null=True, blank=True, related_name="paper_links"
    )
    paper = models.ForeignKey("records.Record", on_delete=models.CASCADE, related_name="linked_from")
    label = models.CharField(max_length=10, choices=Label.choices)
    project_quote = models.TextField(blank=True)
    paper_quote = models.TextField(blank=True)
    reason = models.TextField(blank=True)
    position = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["position", "id"]
        constraints = [
            models.CheckConstraint(
                condition=_exactly_one("submission", "proposal"), name="paperlink_one_subject"
            ),
            *(
                models.UniqueConstraint(
                    fields=[subject, "paper"], condition=Q(**{f"{subject}__isnull": False}),
                    name=f"paperlink_unique_{subject}_paper",
                )
                for subject in ("submission", "proposal")
            ),
            models.CheckConstraint(
                condition=Q(label="related") | (Q(label="builds_on") & ~Q(project_quote="") & ~Q(paper_quote="")),
                name="paperlink_builds_on_has_both_quotes",
            ),
        ]
