"""Conversations and the Turns they hold (ADR-019).

A `TurnCitation` is a pointer with no passage text: text frozen into a transcript
outlives the permission that allowed it. A Conversation lives until its owner
deletes it.
"""
from django.conf import settings
from django.db import models
from pgvector.django import HnswIndex, VectorField

from apps.ai.answers.citations import GENERATED, NO_SOURCES, PARTIAL, UNAVAILABLE

from .embedding_space import VECTOR_COLUMN_DIMENSIONS

_STATE_CHOICES = [
    (GENERATED, "Generated"),
    (NO_SOURCES, "No sources"),
    (UNAVAILABLE, "Unavailable"),
    (PARTIAL, "Partial"),
]


# The only `Turn.state` whose text a model may be shown (ADR-026).
#
# A failed or refused Turn holds an explanation, and a partial one a fragment; a
# refusal shown as a prior answer teaches refusing. This filters the model's view
# only: a reader still sees every Turn.
MODEL_HISTORY_STATES = frozenset({GENERATED})


def model_history_q(prefix: str = "") -> models.Q:
    """The model-history predicate, once, so every path reaching a `Turn` agrees.

    `prefix` is the relation to traverse first. A `Q` rather than a subquery, which
    would semi-join the whole `Turn` table.
    """
    # Missing JSON keys must be admitted explicitly: SQL NOT(NULL) is NULL.
    # Aggregate Turns lack full permission provenance for model-history reuse.
    return models.Q(**{f"{prefix}state__in": MODEL_HISTORY_STATES}) & (
        models.Q(**{f"{prefix}routing__lane__isnull": True})
        | ~models.Q(**{f"{prefix}routing__lane__in": ["listing", "count", "comparison"]})
    )


class TurnQuerySet(models.QuerySet):
    def in_model_history(self):
        """Turns whose text may go into a prompt. See `MODEL_HISTORY_STATES`."""
        return self.filter(model_history_q())


class TurnEmbeddingQuerySet(models.QuerySet):
    def in_model_history(self):
        """Rows whose Turn may be recalled into a prompt."""
        return self.filter(model_history_q("turn__"))


# What a `TurnEmbedding` is a vector of.
TURN_QUESTION_VECTOR = "question"
TURN_ANSWER_VECTOR = "answer"

_VECTOR_KIND_CHOICES = [
    (TURN_QUESTION_VECTOR, "Question"),
    (TURN_ANSWER_VECTOR, "Answer"),
]

# Rows one Turn can hold per space, which bounds the scan for N distinct Turns.
VECTORS_PER_TURN = len(_VECTOR_KIND_CHOICES)


class ConversationManager(models.Manager):
    def owned_by(self, user):
        """Every conversation query starts here - the whole privacy rule."""
        return (
            self.select_related("record")
            .filter(user=user)
            .annotate(turn_count=models.Count("turns"))
        )


class Conversation(models.Model):
    """One person's line of enquiry, optionally about one Record (Paper Chat).

    The cascade from `record` is deliberate: nothing about a withdrawn paper outlives
    it.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ai_conversations",
    )
    record = models.ForeignKey(
        "records.Record",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="ai_conversations",
    )
    title = models.CharField(max_length=200, blank=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ConversationManager()

    class Meta:
        ordering = ["-updated_at", "-id"]
        indexes = [models.Index(fields=["user", "-updated_at"])]
        constraints = [
            models.UniqueConstraint(fields=["user", "record"], condition=models.Q(is_default=True),
                                    name="unique_default_paper_conversation"),
            models.CheckConstraint(condition=models.Q(is_default=False) | models.Q(record__isnull=False),
                                   name="default_conversation_has_record"),
        ]

    def __str__(self) -> str:
        return f"Conversation({self.pk}, user={self.user_id}, record={self.record_id})"


class Turn(models.Model):
    """One question and the answer it produced.

    `state` is stored, not re-derived: "no answer was written" and "the answer was
    empty" are different facts. `resolved_question` is blank unless resolution changed
    the question, kept so a wrong rewrite can be inspected. `widened` means a
    Record-scoped Conversation was asked to search all papers. `reasoning` is stored
    apart from `answer`, is never quotable, and is deleted with the Conversation.
    `had_reasoning` also marks old Turns that have the flag but no text.
    """

    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="turns"
    )
    question = models.TextField()
    resolved_question = models.TextField(blank=True)
    answer = models.TextField(blank=True)
    state = models.CharField(max_length=20, choices=_STATE_CHOICES)
    degraded = models.BooleanField(default=False)
    widened = models.BooleanField(default=False)
    had_reasoning = models.BooleanField(default=False)
    reasoning = models.TextField(blank=True)
    # The validated display summary: never evidence or raw reasoning.
    reasoning_summary = models.TextField(blank=True)
    #: Where it came from: "<engine>/<answer prompt version>".
    reasoning_summary_source = models.CharField(max_length=60, blank=True)
    routing = models.JSONField(default=dict, blank=True)
    listing = models.JSONField(default=dict, blank=True)
    comparison = models.JSONField(default=dict, blank=True)
    #: The research planner's steps and coverage notes (IR-504), never content.
    research = models.JSONField(default=dict, blank=True)
    #: The `ConversationState` revision this Turn committed; null when it
    #: was not delivered or predates IR-592.
    context_revision = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = TurnQuerySet.as_manager()

    class Meta:
        ordering = ["id"]
        indexes = [models.Index(fields=["conversation", "id"])]

    def __str__(self) -> str:
        return f"Turn({self.pk}, conversation={self.conversation_id})"


class ChatSubmission(models.Model):
    """A committed claim before any paid work. Never auto-reclaimed: an interrupted
    process may already have paid a vendor, and keeping the claim stops a retry paying
    twice.
    """

    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="submissions")
    request_id = models.UUIDField()
    fingerprint = models.CharField(max_length=64)
    turn = models.OneToOneField(Turn, on_delete=models.CASCADE, null=True, blank=True, related_name="submission")
    run = models.OneToOneField("ai.AskRun", on_delete=models.CASCADE, null=True, blank=True, related_name="submission")
    finished = models.BooleanField(default=False)
    source_refs = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["conversation", "request_id"],
                                               name="unique_chat_submission_request")]


class ConversationState(models.Model):
    """What the reader was shown and chose, one revision per delivered Turn.

    Record ids only; every read rechecks visibility.
    """

    RECORDED = "recorded"
    CONFLICT = "conflict"
    _BASIS_CHOICES = [(RECORDED, "Recorded"), (CONFLICT, "Conflict")]

    conversation = models.OneToOneField(
        Conversation, on_delete=models.CASCADE, primary_key=True, related_name="context_state"
    )
    revision = models.PositiveIntegerField(default=0)
    basis = models.CharField(max_length=20, choices=_BASIS_CHOICES, default=RECORDED)
    answer_turn = models.ForeignKey(
        Turn, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    request = models.TextField(blank=True)
    retrieval_query = models.TextField(blank=True)
    topic = models.CharField(max_length=200, blank=True)
    filters = models.JSONField(default=dict, blank=True)
    presented = models.JSONField(default=list, blank=True)
    selected = models.JSONField(default=list, blank=True)
    excluded = models.JSONField(default=list, blank=True)
    pending_clarification = models.JSONField(null=True, blank=True)
    #: Record id (as a string) to the active ChunkSet content hash at commit.
    source_versions = models.JSONField(default=dict, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"ConversationState({self.conversation_id}, revision={self.revision})"


class TurnCitation(models.Model):
    """Where one citation in a stored answer pointed. No text, deliberately."""

    turn = models.ForeignKey(
        Turn, on_delete=models.CASCADE, related_name="citations"
    )
    marker = models.PositiveSmallIntegerField()
    record = models.ForeignKey(
        "records.Record", on_delete=models.CASCADE, related_name="+"
    )
    chunk = models.ForeignKey(
        "ai.DocumentChunk",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    page = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["marker", "id"]

    def __str__(self) -> str:
        return f"TurnCitation(turn={self.turn_id}, marker={self.marker})"


class TurnEmbedding(models.Model):
    """One vector of one Turn, under one embedding space.

    `question` is the retrieval vector, stored free. `answer` is a separate vendor
    call, so a Turn can be found by a fact its question never named.

    Both use `embed_query`, answers included: recall is one `ORDER BY distance`, and
    document vectors would put two incomparable scales in it (ADR-026).
    """

    turn = models.ForeignKey(Turn, on_delete=models.CASCADE, related_name="embeddings")
    space = models.ForeignKey(
        "ai.EmbeddingSpace", on_delete=models.CASCADE, related_name="turn_embeddings"
    )
    # Rows written before `kind` existed were all question vectors.
    kind = models.CharField(
        max_length=20, choices=_VECTOR_KIND_CHOICES, default=TURN_QUESTION_VECTOR
    )
    embedding = VectorField(dimensions=VECTOR_COLUMN_DIMENSIONS)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = TurnEmbeddingQuerySet.as_manager()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["turn", "space", "kind"],
                name="unique_turn_vector_per_space_and_kind",
            ),
        ]
        indexes = [
            HnswIndex(
                name="turn_embedding_hnsw_idx",
                fields=["embedding"],
                m=16,
                ef_construction=64,
                opclasses=["vector_cosine_ops"],
            ),
        ]

    def __str__(self) -> str:
        return (
            f"TurnEmbedding(turn={self.turn_id}, space={self.space_id}, "
            f"kind={self.kind})"
        )
