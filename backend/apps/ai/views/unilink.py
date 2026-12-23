"""UniLink's routes (IR-1454). Each answers 404 while UniLink is off."""

from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from apps.ai.unilink import UniLinkOffSwitch, results, submissions
from apps.ai.unilink.serializers import SubmissionDetailSerializer, SubmissionSerializer, SubmitSerializer

NOT_A_PROPOSAL = "UniLink starts from a proposal. This is not one."
NOT_OPEN = "UniLink can't read this proposal yet."


class SubmissionThrottle(UserRateThrottle):
    scope = "unilink_submission"


class SubmissionDayThrottle(UserRateThrottle):
    scope = "unilink_submission_day"


class SubmissionListView(UniLinkOffSwitch, generics.ListAPIView):
    """GET lists your own submissions. POST `{title, text}` or `{proposal}` starts one and answers 202."""

    permission_classes = [IsAuthenticated]
    serializer_class = SubmissionSerializer

    def get_queryset(self):
        return submissions.mine(self.request.user)

    def post(self, request):
        sent = SubmitSerializer(data=request.data)
        sent.is_valid(raise_exception=True)
        fields = dict(sent.validated_data)
        if "proposal" in fields:
            fields["proposal"] = self._own_proposal(fields["proposal"])
        self._count(request)
        submission = submissions.submit(request.user, **fields)
        return Response(SubmissionSerializer(submission).data, status=status.HTTP_202_ACCEPTED)

    def _count(self, request):
        """Count one submission. Here and not in ``throttle_classes``, so a refused one costs nothing."""
        for throttle in (SubmissionThrottle(), SubmissionDayThrottle()):
            if not throttle.allow_request(request, self):
                self.throttled(request, throttle.wait())

    def _own_proposal(self, record_id):
        try:
            record = submissions.own_open_proposal(self.request.user, record_id)
        except submissions.NotAProposal:
            raise ValidationError({"proposal": [NOT_A_PROPOSAL]}) from None
        except submissions.NotOpen as exc:
            raise ValidationError(
                {"proposal": [NOT_OPEN], "reasons": [reason.value for reason in exc.reasons]}) from None
        if record is None:
            raise Http404
        return record


class SubmissionView(UniLinkOffSwitch, generics.GenericAPIView):
    """GET or DELETE one of your own. For anyone else it doesn't exist."""

    permission_classes = [IsAuthenticated]

    def _mine(self, pk):
        return get_object_or_404(submissions.mine(self.request.user), pk=pk)

    def get(self, request, pk):
        submission = self._mine(pk)
        return Response({**SubmissionDetailSerializer(submission).data, **results.of_submission(submission, request.user)})

    def delete(self, request, pk):
        """Everything found for it goes too."""
        submissions.delete(self._mine(pk))
        return Response(status=status.HTTP_204_NO_CONTENT)
