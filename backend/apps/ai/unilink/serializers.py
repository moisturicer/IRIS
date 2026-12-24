"""What the UniLink routes accept and return (IR-1454). Only the fields named here leave IRIS."""

from __future__ import annotations

import re

from rest_framework import serializers

from apps.ai.models import UniLinkSubmission
from core.text_limits import too_long, too_long_message

TITLE_MAX_LENGTH = 500
EXCERPT_LENGTH = 200

ONE_OR_THE_OTHER = "Send your idea as text, or name one of your proposals, not both."
TITLE_IS_THE_PROPOSALS = "A proposal keeps its own title."
DETAILS_ARE_THE_PROPOSALS = "A proposal keeps its own details."
#: Typed beside the idea. The names among them are never sent to a model.
DETAILS = ("keywords", "have", "need", "proponents", "adviser")
TOO_SHORT = "Write at least two sentences about your idea."

#: A full stop here doesn't end a sentence: always, before a small letter, and before a number.
_ABBREVIATION = re.compile(
    r"\b(?:[Ee]\.g|[Ii]\.e|[Vv]s|[Cc]f|[Ff]ig|Dr|Mrs?|Ms|Prof|Engr)\."
    r"|\b(?:etc|et al|(?:[A-Za-z]\.)+[A-Za-z])\.(?!\s+[A-Z])"
    r"|\b[Nn]os?\.(?=\s*\d)"
)
#: The second form is a missing space, the third a new line that isn't a wrapped one.
_SENTENCE_END = re.compile(r"[.!?]+[\"'”’)\]]*\s+|(?<=[a-z0-9])[.!?](?=[A-Z])|\n+(?![a-z])")


def sentences(text: str) -> int:
    """How many sentences ``text`` has. One word alone isn't one."""
    pieces = _SENTENCE_END.split(_ABBREVIATION.sub("", text))
    return sum(len(piece.split()) > 1 for piece in pieces)


class SubmitSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=TITLE_MAX_LENGTH, required=False, allow_blank=True)
    text = serializers.CharField(required=False, allow_blank=True)
    keywords = serializers.CharField(max_length=500, required=False, allow_blank=True)
    have = serializers.CharField(required=False, allow_blank=True)
    need = serializers.CharField(required=False, allow_blank=True)
    proponents = serializers.CharField(max_length=1000, required=False, allow_blank=True)
    adviser = serializers.CharField(max_length=250, required=False, allow_blank=True)
    proposal = serializers.IntegerField(required=False, min_value=1)

    def validate_text(self, text):
        if too_long(text):
            raise serializers.ValidationError(too_long_message("Your idea"))
        if sentences(text) < 2:
            raise serializers.ValidationError(TOO_SHORT)
        return text

    def validate(self, attrs):
        if ("text" in attrs) == ("proposal" in attrs):
            raise serializers.ValidationError({"detail": ONE_OR_THE_OTHER})
        if "proposal" in attrs and attrs.get("title"):
            raise serializers.ValidationError({"title": [TITLE_IS_THE_PROPOSALS]})
        if "proposal" in attrs and any(attrs.get(name) for name in DETAILS):
            raise serializers.ValidationError({"detail": DETAILS_ARE_THE_PROPOSALS})
        # They are read as one text, so they share its limit.
        if too_long("".join(attrs.get(name, "") for name in ("text", "keywords", "have", "need"))):
            raise serializers.ValidationError({"text": [too_long_message("Your idea, with what you have and need,")]})
        return attrs


class SubmissionSerializer(serializers.ModelSerializer):
    """One row of the list."""

    proposal = serializers.SerializerMethodField()
    excerpt = serializers.SerializerMethodField()

    class Meta:
        model = UniLinkSubmission
        fields = ["id", "kind", "title", "excerpt", "proposal", "state", "reason", "created_at", "updated_at"]

    def get_proposal(self, submission):
        proposal = submission.proposal
        return {"id": proposal.pk, "title": proposal.title} if proposal else None

    def get_excerpt(self, submission) -> str:
        text = " ".join(submission.text.split())
        return text if len(text) <= EXCERPT_LENGTH else f"{text[:EXCERPT_LENGTH].rstrip()}…"


class SubmissionDetailSerializer(SubmissionSerializer):
    class Meta(SubmissionSerializer.Meta):
        fields = ["id", "kind", "title", "text", *DETAILS, "proposal", "state", "reason", "created_at", "updated_at"]

    def get_proposal(self, submission):
        """The owner's own Proposal, as its page shows it."""
        proposal = submission.proposal
        if proposal is None:
            return None
        adviser = proposal.adviser
        return {
            "id": proposal.pk, "title": proposal.title, "abstract": proposal.abstract or "",
            "authors": [author.name for author in proposal.authors.all()],
            "adviser": (adviser.get_full_name() or adviser.email) if adviser else "",
            "classification_name": proposal.classification.name if proposal.classification else "",
        }
