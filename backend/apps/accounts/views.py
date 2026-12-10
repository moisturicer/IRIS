import re

from django.conf import settings
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from django.utils.cache import add_never_cache_headers
from rest_framework.throttling import UserRateThrottle
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from core.enums import RequestStatus, RoleName, SessionEndReason
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from core.permissions import (
    IsAccountAdmin,
    IsAdmin,
    IsSystemAdmin,
    STAFF_ROLES,
    is_system_admin,
    role_change_refusal,
)
from core.pagination import LargeResultsPagination
from core.text_limits import too_long, too_long_message
from core.throttling import UserBurstThrottle
from apps.audit.services import create_audit_event
from apps.audit import retention
from apps.audit.models import AuditEvent
from . import people_search, profile, public_profile, sign_in_audit
from .models import User, College, Department, Course, RoleRequest, SystemSetting, UserSession
from . import refresh_cookie
from .authentication import IdleAwareTokenRefreshSerializer
from .serializers import (
    UserSerializer, UserListSerializer, AdviserOptionSerializer, MeSerializer, PhotoUploadSerializer, RegisterSerializer, ChangePasswordSerializer,
    CollegeSerializer, DepartmentSerializer, CourseSerializer,
    RoleRequestSerializer, SystemSettingSerializer, NoticeAnswerSerializer, PublishNoticeSerializer, AiAnswerChangeSerializer,
)
from . import ai_answer
from .models import DataNotice, NoticeDraft
from .notice import (
    accounts_to_answer, answer_notice, answer_payload, draft_payload, notice_payload, publish_notice,
    save_draft,
    requires_answer, version_payload,
)
from .models import RecoveryPurpose
from .recovery import service as recovery_service
from .recovery.views import INVALID_LINK
from .services import approve_role_request, decline_role_request

#: RDCO's account acts leave a System Admin's account alone (ADR-051 §5).
LEAVE_SYSTEM_ADMIN_ALONE = "A System Admin's account is managed only in Django's admin site."


def _refused(detail):
    return Response({"detail": detail}, status=status.HTTP_403_FORBIDDEN)


def _refuse_system_admin(user):
    """A 403 when `user` is a System Admin, whose account no API act touches; else None."""
    return _refused(LEAVE_SYSTEM_ADMIN_ALONE) if is_system_admin(user) else None
from .credentials import set_password_and_invalidate
from .sessions import (
    end_all_sessions, end_session, start_session, require_eligible_account, refuse_if_ended,
    revoke_token,
)
from .lockout import LOCKED_BY_ADMIN
from .throttles import (
    LoginBurstThrottle, LoginThrottle, PersonalDataExportThrottle, RegisterBurstThrottle, RegisterThrottle,
)
from .personal_data import EXPORT_FORMAT, SECTIONS, build_export


class RegisterView(generics.CreateAPIView):
    serializer_class   = RegisterSerializer
    permission_classes = [AllowAny]
    throttle_classes   = [RegisterBurstThrottle, RegisterThrottle]

    def perform_create(self, serializer):
        from rest_framework.exceptions import ValidationError

        from . import unverified
        from .recovery import limits

        email = serializer.validated_data["email"]
        with transaction.atomic():
            unverified.lock_address(email)
            earlier = unverified.replaceable_for(email)
            # Refuse before replacing anything: a full recipient would otherwise
            # get no link, because the send path drops it quietly (IR-705). The
            # earlier accounts' addresses count too, since the limit's key keeps
            # the letter case as typed, so "Ana@" can't dodge what "ana@" spent.
            waits = [recovery_service.recipient_wait(address)
                     for address in {email, *(user.email for user in earlier)}]
            if any(wait is not None for wait in waits):
                raise limits.Throttled(max(wait for wait in waits if wait is not None))
            unverified.replace(earlier)
            if not unverified.address_is_free(email):  # linked since validation
                raise ValidationError({"email": [unverified.ALREADY_REGISTERED]})
            user = serializer.save()

            # Create a RoleRequest so admins can approve/decline
            role_name = getattr(serializer, "_role_name", None)
            if role_name:
                from .models import Role
                try:
                    role = Role.objects.get(name=role_name)
                    RoleRequest.objects.create(user=user, requested_role=role)
                except Role.DoesNotExist:
                    pass  # Unknown role — skip silently

            # IR-659: with the account, in its transaction. The account is the row's
            # user, so no address is copied into metadata (as ADR-045's events).
            create_audit_event(AuditEvent.ACCOUNT_REGISTERED, user, metadata={"requested_role": role_name or None})

            # The verification email goes the resend's way (ADR-045 §6, IR-643):
            # an intent committed with the account, mailed by a worker after
            # commit, under the same limits. A rollback leaves no intent and
            # sends nothing.
            recovery_service.admit_request(RecoveryPurpose.EMAIL_VERIFICATION, user.email)

    def handle_exception(self, exc):
        from .recovery import limits
        from .recovery.views import rate_limited

        if isinstance(exc, limits.Throttled):
            return rate_limited(exc.retry_after)  # ADR-045's retry guidance
        return super().handle_exception(exc)


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [LoginBurstThrottle, LoginThrottle]

    @transaction.atomic
    def post(self, request):
        from django.contrib.auth import authenticate
        # A list, an object or a number used to reach the password hasher and
        # answer 500 (IR-923). It is not a credential attempt, so it is refused
        # before authenticate: not audited, and not counted towards the lock.
        malformed = Response(
            {"detail": "Email and password must be text."},
            status=status.HTTP_400_BAD_REQUEST,
        )
        if not isinstance(request.data, dict):
            return malformed
        email    = request.data.get("email")
        password = request.data.get("password")
        if any(v is not None and not isinstance(v, str) for v in (email, password)):
            return malformed
        # The Django request, not DRF's wrapper: axes marks a lockout by setting
        # `axes_locked_out` on the request it is given, and its middleware reads
        # it from the Django one. Through the wrapper the mark was lost, so a
        # locked account was told "Invalid credentials." even with the right
        # password, and no 429 was ever sent (IR-555).
        user = authenticate(request._request, username=email, password=password)
        if user:
            # A password change or account lock may have committed since
            # authenticate read the credentials. Serialize that check and
            # token issuance with those actions on the account row.
            verified_hash = user.password
            user = User.objects.select_for_update().get(pk=user.pk)
            if user.password != verified_hash or not user.is_active:
                user = None
        if not user:
            # Axes's lockout reply replaces this one, and its callable writes the row (IR-659).
            if not sign_in_audit.axes_refused(request):
                sign_in_audit.refused(email, sign_in_audit.INVALID_CREDENTIALS)
            return Response({"detail": "Invalid credentials."}, status=status.HTTP_401_UNAUTHORIZED)
        if not user.is_verified:
            sign_in_audit.refused(email, sign_in_audit.UNVERIFIED, user=user)
            return Response({"detail": "Email not verified."}, status=status.HTTP_403_FORBIDDEN)
        if user.is_locked:
            # RDCO's lock: it lifts only when RDCO unlocks, so no `unlock_at` (IR-555).
            sign_in_audit.refused(email, LOCKED_BY_ADMIN, user=user)
            return Response(
                {"detail": "Account is locked.", "code": LOCKED_BY_ADMIN},
                status=status.HTTP_403_FORBIDDEN,
            )

        # A session the inactivity rule can end, its id inside both tokens (IR-166),
        # minted under the account's row lock (ADR-045 §4). A reset holds the
        # same lock, so this either finishes before it -- and the reset ends
        # this session -- or runs after it and sees the password hash this
        # request did not check, and refuses. It can never pair the old
        # password with the new credential version.
        with transaction.atomic():
            locked = User.objects.select_for_update().get(pk=user.pk)
            if locked.password != user.password:
                sign_in_audit.refused(email, sign_in_audit.INVALID_CREDENTIALS)
                return Response({"detail": "Invalid credentials."}, status=status.HTTP_401_UNAUTHORIZED)
            # "Keep me signed in" (ADR-072 decision 3): a JSON true only.
            remember = request.data.get("remember") is True
            refresh = start_session(locked, remember=remember)
        create_audit_event("LOGIN", user, metadata={"email": user.email})
        session = UserSession.objects.get(id=refresh["sid"])
        response = Response({
            "access":  str(refresh.access_token),
            # The refresh token is only in the HttpOnly cookie (ADR-072).
            "remembered": session.remembered,
            # The signed-in user's own payload, `review_access` included, so
            # the landing after sign-in needs no second request (IR-415).
            "user":    MeSerializer(user).data,
            # ADR-054 (IR-789): true means every other request will be refused
            # with `notice_acceptance_required` until the person answers, so the
            # client shows the notice instead of loading the app.
            "notice_answer_required": requires_answer(user),
        })
        refresh_cookie.set_cookie(response, refresh, session)
        return response


class RefreshView(APIView):
    """`POST /auth/token/refresh/`, reading the refresh token from its cookie (ADR-072).

    Answers a new access token and `remembered` in the body and the rotated
    refresh token in the cookie. With no cookie, `401 no_session`: the browser
    was never signed in, which is not a session that ended. Any refusal clears
    the cookie, so a browser stops presenting a token the server has refused.
    """
    authentication_classes = []
    permission_classes = [AllowAny]

    def get_authenticate_header(self, request):
        # With no authentication classes DRF answers a refused session 403;
        # this keeps it 401, as simplejwt's own refresh view did.
        return 'Bearer realm="api"'

    def post(self, request):
        refresh_cookie.require_first_party(request)
        token = refresh_cookie.read(request)
        if token is None:
            return Response(
                {"detail": "Not signed in.", "code": "no_session"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        serializer = IdleAwareTokenRefreshSerializer(data={"refresh": token}, context={"request": request})
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError as exc:
            raise InvalidToken(exc.args[0]) from exc
        data = serializer.validated_data
        response = Response({"access": data["access"], "remembered": serializer.session.remembered})
        refresh_cookie.set_cookie(response, data.get("refresh", token), serializer.session)
        return response

    def handle_exception(self, exc):
        response = super().handle_exception(exc)
        if response.status_code == status.HTTP_401_UNAUTHORIZED:
            refresh_cookie.clear_cookie(response)
        return response


class RegistrationPolicyView(APIView):
    """Public registration rules needed before a visitor submits the form."""
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"email_domains": settings.REGISTRATION_EMAIL_DOMAINS})


class CurrentNoticeView(APIView):
    """
    GET /auth/notice/
    The current data notice (ADR-054, IR-789). Public, because registration
    shows it before there is an account. A signed-in caller also gets `answer`
    (their last answer, or null) and `answer_required`, which is what the
    frontend reads to decide whether to show the pop-up. Reachable while the
    notice is unanswered: it is what the person must read.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        notice = DataNotice.current()
        if notice is None:
            return Response({"detail": "No data notice has been published."}, status=status.HTTP_404_NOT_FOUND)
        data = notice_payload(notice)
        user = request.user
        if user and user.is_authenticated:
            data["answer"] = answer_payload(user)
            data["answer_required"] = requires_answer(user)
        return Response(data)


class NoticeVersionsView(APIView):
    """
    GET  /auth/notice/versions/   every version, newest first, with who published it
    POST /auth/notice/versions/   {based_on_version, text}: publish the next version

    ADR-051 decisions 16-17 as amended by ADR-063 decision 9 (IR-799, IR-972).
    **Only RDCO** reads the history and publishes, on Setup's Notice section;
    the System Admin sees each publication in the Audit Log. A publish takes
    effect at once and is refused with 409 `notice_stale` when a newer version
    exists than the one it started from. Publishing is not answering: the
    publisher answers the new version like everyone else, so this route stays
    behind the sign-in block.
    """

    permission_classes = [IsAdmin]

    def get(self, request):
        notices = DataNotice.objects.select_related("published_by").order_by("-number")
        return Response([version_payload(n) for n in notices])

    def post(self, request):
        serializer = PublishNoticeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        notice = publish_notice(request.user, **serializer.validated_data)
        return Response(version_payload(notice), status=status.HTTP_201_CREATED)


class NoticeDraftView(APIView):
    """
    GET    /auth/notice/draft/   the saved draft, or null (IR-1138)
    PUT    /auth/notice/draft/   {based_on_version, text}: keep it, replacing any earlier one
    DELETE /auth/notice/draft/   discard it

    RDCO only, like publishing. A draft is not a version: nobody else reads it,
    it is not counted in the impact and nobody is asked to answer it.
    """
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        return Response(draft_payload(NoticeDraft.objects.select_related("updated_by").first()))

    def put(self, request):
        serializer = PublishNoticeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        draft = save_draft(request.user, **serializer.validated_data)
        return Response(draft_payload(draft))

    def delete(self, request):
        NoticeDraft.objects.all().delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class NoticeImpactView(APIView):
    """
    GET /auth/notice/versions/impact/
    How many accounts a new version would make answer, shown before publishing
    (IR-799). Every live account: nobody can have answered a version not yet
    published. RDCO only, as publishing is.
    """
    permission_classes = [IsAdmin]

    def get(self, request):
        current = DataNotice.current()
        return Response({
            "current_version": None if current is None else current.number,
            "accounts_to_answer": accounts_to_answer(),
        })


class AnswerNoticeView(APIView):
    """
    POST /auth/notice/answer/   {notice_version, agree_dpa, ai_consent}
    Answer the current notice (ADR-054 decisions 1-4). Everyone answers, office
    staff and the System Admin included. 409 `notice_stale` with the current
    notice when `notice_version` is not it. Saying No to AI is a complete answer.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = NoticeAnswerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        papers = data.get("papers")
        previous = request.user.ai_consent
        # A No becoming a Yes says which papers it covers, here as in Settings
        # (ADR-054 decision 13). Checked before anything is written.
        ai_answer.require_papers_choice(previous, data["ai_consent"], papers)
        with transaction.atomic():
            answer_notice(request.user, notice_version=data["notice_version"], ai_consent=data["ai_consent"])
            ids = ai_answer.include_papers(
                request.user, papers=papers if ai_answer.becomes_yes(previous, data["ai_consent"]) else None,
            )
            ai_answer.audit_sweep(
                request.user, previous=previous, new=data["ai_consent"], papers=papers, ids=ids,
            )
        return Response(
            {
                "answer": answer_payload(request.user),
                "answer_required": requires_answer(request.user),
                "papers_updated": len(ids),
            },
            status=status.HTTP_201_CREATED,
        )


class AiAnswerView(APIView):
    """
    POST /users/me/ai-answer/   {ai_consent, papers?}
    Change the signed-in person's own AI answer (ADR-054 decisions 11-13, IR-791).
    There is no id in the path or body: nobody changes another account's answer.
    Blocked, like every route, until the current notice is answered.

    Yes to No changes the answer and no paper. No to Yes requires `papers`:
    `all` (also the papers they are Contact person of that hold a No, sent on
    through the disclosure gate) or `from_now`; 400 `papers_choice_required`
    otherwise. Saying the same thing again changes nothing: `changed: false`.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = AiAnswerChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        result = ai_answer.change_ai_answer(
            request.user, ai_consent=data["ai_consent"], papers=data.get("papers"),
        )
        return Response(result, status=status.HTTP_200_OK)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_cookie.require_first_party(request)
        # Ended through the access token in hand, which is the one this request
        # was authenticated with; the refresh token in the cookie may be stale.
        sid = request.auth.get("sid") if request.auth else None
        if sid:
            end_session(sid, SessionEndReason.LOGOUT)
        try:
            # From the cookie only, never the body (ADR-072 decision 1).
            token = RefreshToken(refresh_cookie.read(request))
            token.blacklist()
            create_audit_event("LOGOUT", request.user, metadata={"email": request.user.email})
        except Exception:
            pass
        response = Response({"detail": "Logged out."})
        refresh_cookie.clear_cookie(response)
        return response


class ActivateView(APIView):
    """
    RETIRED (IR-643, ADR-045 §8): `GET /auth/activate/<uid>/<token>/`, the
    link shape emailed before IR-928. Verification links are single-use
    `RecoveryToken`s now, so this verifies no one: it gives the recovery
    contract's one "invalid link" answer, which points to a new email, and
    changes nothing. No Django default-generator token is accepted anywhere.
    """
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, uidb64, token):
        response = Response(INVALID_LINK, status=status.HTTP_400_BAD_REQUEST)
        response["Cache-Control"] = "no-store"
        return response


class ActivateConfirmView(APIView):
    """
    RETIRED (IR-643, ADR-045 §8): `POST /auth/activate/`, IR-928's body form
    of the same old link. Kept answering, rather than removed, so a page
    cached from before the change shows "request a new email" instead of a
    404. Reads nothing it is sent and changes nothing.
    """
    authentication_classes = []
    permission_classes = [AllowAny]
    parser_classes = [JSONParser]

    def post(self, request):
        response = Response(INVALID_LINK, status=status.HTTP_400_BAD_REQUEST)
        response["Cache-Control"] = "no-store"
        return response


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # The same invalidation as a reset (ADR-045 §4): every session ends,
        # this one included, and so does any outstanding reset link.
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=request.user.pk)
            require_eligible_account(user)
            if user.credential_version != request.user.credential_version:
                from .authentication import CredentialsChanged
                raise CredentialsChanged()
            sid = request.auth.get("sid") if request.auth else None
            if sid:
                refuse_if_ended(sid)
            request.user = user
            serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
            serializer.is_valid(raise_exception=True)
            set_password_and_invalidate(user, serializer.validated_data["new_password"], timezone.now())
            create_audit_event(AuditEvent.PASSWORD_CHANGED, user)
            # The same non-secret notice a reset sends (IR-820, ASVS 2.2.3 and
            # 2.5.5), so a change made from a stolen session reaches the owner.
            # After commit, and best effort: it can never undo the change.
            user_id = user.pk
            transaction.on_commit(lambda: recovery_service.notify_password_changed(user_id))
        return Response({"detail": "Password changed. Sign in again with your new password.",
                         "code": SessionEndReason.PASSWORD_CHANGED})


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class   = MeSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class MeTourSeenView(APIView):
    """`POST /users/me/tours/<key>/`: the signed-in person has been shown tour `key` (IR-1342).

    There is no id in the address: it marks `request.user` and nobody else, and
    writes `tours_seen` alone. An unknown key is a 400. Marking a tour again is
    a no-op that answers the same way, so a retried request is harmless.
    Taking a tour again from Settings needs nothing here: Settings starts a
    tour whether or not it was seen.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, key):
        from apps.accounts import tours

        try:
            seen = tours.mark_seen(request.user, key)
        except tours.UnknownTour:
            return Response({"detail": "There is no such tour."}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"tours_seen": seen})


class MeToursOffView(APIView):
    """`PUT /users/me/tours-off/` with `{"off": true|false}` (IR-1349).

    "Don't show tours again", from a tour's card or Settings › Help. Like
    `MeTourSeenView` it acts on `request.user` alone and writes `tours_off`
    alone. Anything but a JSON boolean is a 400, so `"false"` can never be
    read as set.
    """

    permission_classes = [IsAuthenticated]

    def put(self, request):
        from apps.accounts import tours

        off = request.data.get("off") if isinstance(request.data, dict) else None
        if not isinstance(off, bool):
            return Response({"detail": "Send off as true or false."}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"tours_off": tours.set_off(request.user, off)})


class PersonalDataExportView(APIView):
    """One JSON file of the signed-in person's own data (ADR-051 decision 13, IR-786).

    There is no id in the address and none to guess: the data is always the
    caller's, so no role can read another person's through it (the System Admin
    and RDCO included). Each download is audited, counts against a budget of its
    own, and is never cached -- by the browser or by a proxy on the way.
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [UserBurstThrottle, UserRateThrottle, PersonalDataExportThrottle]

    def get(self, request):
        payload = build_export(request.user)
        create_audit_event(
            AuditEvent.PERSONAL_DATA_EXPORTED,
            request.user,
            metadata={"format": EXPORT_FORMAT, "sections": sorted(SECTIONS)},
        )
        response = Response(payload)
        response["Content-Disposition"] = 'attachment; filename="iris-my-data.json"'
        add_never_cache_headers(response)
        response["Cache-Control"] = "no-store, private"
        return response


class MePhotoView(APIView):
    """
    `PUT /users/me/photo/` (multipart) and `DELETE /users/me/photo/` (IR-695).

    Both act on `request.user` and on nobody else, so there is no path or body
    that names another person's photo to change.
    """
    permission_classes = [IsAuthenticated]
    parser_classes     = [MultiPartParser]

    def put(self, request):
        serializer = PhotoUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # Scanned like every upload, though it is re-encoded (ADR-074).
        from apps.documents.scanning import upload_problem

        problem = upload_problem(serializer.validated_data["photo"], user=request.user, where="profile_photo")
        if problem:
            return Response({"photo": [problem], "detail": problem}, status=status.HTTP_400_BAD_REQUEST)
        profile.set_photo(request.user, serializer.validated_data["photo"], serializer.crop)
        return Response({"photo_url": profile.photo_url(request.user)})

    def delete(self, request):
        profile.remove_photo(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class UserPhotoView(APIView):
    """
    `GET /users/<id>/photo/`: a person's photo, for any signed-in user (IR-695).

    The only way to read one. The file lives under MEDIA_ROOT, which no URL
    serves, so reading it needs a valid token like every other route. A person
    with no photo, a deactivated account and an id that does not exist all
    answer the same 404.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        owner = User.objects.filter(pk=pk, is_active=True).only("id", "photo", "photo_version").first()
        if owner is None or not owner.photo:
            raise Http404
        try:
            stored = owner.photo.open("rb")
        except FileNotFoundError:
            raise Http404
        response = FileResponse(stored, content_type="image/jpeg")
        response["X-Content-Type-Options"] = "nosniff"
        # `photo_url` carries `?v=`, which changes with the photo, so a copy
        # fetched under the current version is never stale. Private: a shared
        # cache must not keep a photo only signed-in users may read.
        current = request.query_params.get("v") == str(owner.photo_version)
        response["Cache-Control"] = "private, max-age=86400" if current else "private, no-cache"
        return response


class PublicProfileView(APIView):
    """
    `GET /users/<id>/profile/`: a person's public profile, for any signed-in
    user (IR-696).

    The person alone, with no lists: those are paged routes of their own. A
    suspended, inactive, unverified or unapproved account, a System Admin and
    a missing id all answer the same 404 (`public_profile.person_or_404`).
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        return Response(public_profile.profile_payload(public_profile.person_or_404(pk)))


class PublicProfilePapersView(APIView):
    """
    A person's published papers, newest first, ten at a time (IR-696).

    Discover's visibility, so nothing unpublished is listed; each paper carries
    its view count, and the list's `count` (IR-1133). A subclass says which papers.
    """
    permission_classes = [IsAuthenticated]

    def papers(self, viewer, person):
        raise NotImplementedError

    def get(self, request, pk):
        person = public_profile.person_or_404(pk)
        rows = self.papers(request.user, person)
        return Response(public_profile.paginate(
            request, rows, public_profile.PAPERS_PAGE_SIZE, public_profile.paper_payload,
            with_count=True,
        ))


class PublicProfileResearchView(PublicProfilePapersView):
    """`GET /users/<id>/profile/research/`: the published papers the person owns."""

    def papers(self, viewer, person):
        return public_profile.research_papers(viewer, person)


class PublicProfileAdvisedView(PublicProfilePapersView):
    """`GET /users/<id>/profile/advised/`: the published papers they were the Adviser on."""

    def papers(self, viewer, person):
        return public_profile.advised_papers(viewer, person)


class PublicProfileCollaboratorsView(APIView):
    """
    `GET /users/<id>/profile/collaborators/`: other accounts that shared a
    published paper with the person, most papers shared first (IR-696).
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        person = public_profile.person_or_404(pk)
        rows = public_profile.collaborators(request.user, person)
        return Response(public_profile.paginate(
            request, rows, public_profile.COLLABORATORS_PAGE_SIZE,
            lambda row: public_profile.collaborator_payload(*row),
        ))


class InterestSuggestionsView(APIView):
    """`GET /users/interests/?q=mach`: existing interests that contain `q` (IR-695)."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(profile.suggest_interests(request.query_params.get("q", "")))


class PeopleSearchView(APIView):
    """`GET /users/search/`: Discover's people results, for signed-in readers."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(people_search.search(request))


def _verified_unless_system_admin(actor, users):
    """RDCO sees verified accounts only; the System Admin sees every one
    (ADR-051 decision 22, IR-705). An unverified one is then a 404 to RDCO,
    the same as an account that doesn't exist."""
    return users if is_system_admin(actor) else users.filter(is_verified=True)


class UserListView(generics.ListAPIView):
    """
    GET /users/?search=&role=

    `role` narrows the list: a role name, or `office` for the four office
    roles (IR-1138). Each row carries `last_login` and the affiliation names
    the Users page shows as Unit and Last active.
    """
    serializer_class   = UserListSerializer
    permission_classes = [IsAuthenticated, IsAccountAdmin]
    # A deleted account leaves the Users page (ADR-051 §11, IR-785).
    queryset           = (
        User.objects.filter(deleted_at__isnull=True)
        .select_related(
            "role",
            "adviser_profile__college", "adviser_profile__department",
            "student_profile__course__department__college",
        )
        .order_by("-date_joined")
    )
    # The default SearchFilter matches nothing until a view names its fields,
    # so the Users page's search box listed everyone (IR-478).
    search_fields      = ["email", "first_name", "last_name"]

    def get_queryset(self):
        users = _verified_unless_system_admin(self.request.user, super().get_queryset())
        role = self.request.query_params.get("role")
        if role == "office":
            return users.filter(role__name__in=STAFF_ROLES)
        if role:
            return users.filter(role__name=role)
        return users


class AdviserListView(generics.ListAPIView):
    """
    GET /users/advisers/
    Returns all active users whose role is "Adviser".
    Used by the record creation form so students can pick their adviser.
    Any authenticated user may call this endpoint, which is why it serializes
    only the picker's fields and no account state (IR-587).
    """
    serializer_class   = AdviserOptionSerializer
    permission_classes = [IsAuthenticated]
    pagination_class   = LargeResultsPagination  # advisers list is small; return them all at once

    def get_queryset(self):
        return (
            User.objects
            .filter(role__name=RoleName.ADVISER, is_active=True, is_verified=True)
            .select_related("role")
            .order_by("last_name", "first_name")
        )


class UserDetailView(generics.RetrieveUpdateAPIView):
    serializer_class   = UserSerializer
    permission_classes = [IsAuthenticated, IsAccountAdmin]
    queryset           = User.objects.filter(deleted_at__isnull=True)

    def get_queryset(self):
        return _verified_unless_system_admin(self.request.user, super().get_queryset())

    def update(self, request, *args, **kwargs):
        return _refuse_system_admin(self.get_object()) or super().update(request, *args, **kwargs)


class ChangeUserRoleView(APIView):
    """
    PATCH /users/<id>/role/ -- change a user's role by name or ID.

    The System Admin gives office roles and RDCO gives Student or Adviser
    (ADR-051 §4, amended); `role_change_refusal` says who may give what.
    """
    permission_classes = [IsAuthenticated, IsAccountAdmin]

    def patch(self, request, pk):
        from .models import Role
        # An unverified account is a 404 to RDCO, as in UserDetailView (ADR-051
        # decision 22, IR-705); the System Admin still sees it.
        user = get_object_or_404(_verified_unless_system_admin(request.user, User.objects.all()), pk=pk)

        role_name = request.data.get("role_name")
        role_id   = request.data.get("role")

        if role_name:
            try:
                role = Role.objects.get(name=role_name)
            except Role.DoesNotExist:
                return Response({"detail": f"Role '{role_name}' not found."}, status=400)
        elif role_id:
            try:
                role = Role.objects.get(pk=role_id)
            except Role.DoesNotExist:
                return Response({"detail": "Role not found."}, status=400)
        else:
            return Response({"detail": "role_name or role is required."}, status=400)

        refusal = role_change_refusal(request.user, user, role)
        if refusal is not None:
            return _refused(refusal)
        user.assign_role(role)

        create_audit_event(
            "ROLE_CHANGE", request.user,
            metadata={"target_user": user.email, "new_role": role.name},
        )

        from core.utils import send_email_async
        from django.conf import settings
        send_email_async(
            subject="[IRIS] Your role has been updated",
            message=(
                f"Hello {user.first_name},\n\n"
                f"An administrator has updated your IRIS role to: {role.name}.\n\n"
                f"You may need to log out and back in for the change to take effect.\n\n"
                f"Log in at: {settings.FRONTEND_URL}/login\n\n"
                f"— The IRIS Team"
            ),
            recipient_list=[user.email],
        )

        return Response(UserSerializer(user).data)


class OfficeCoordinatorView(APIView):
    """
    PATCH /users/<id>/coordinator/  {"is_office_coordinator": bool}

    ADR-032 §4: the System Admin grants or revokes the coordinator flag, as it
    gives office roles (ADR-051 §4, amended). A coordinator may assign, reassign
    and withdraw reviewer seats in the office their role staffs, so granting it
    to a user with no office role is refused rather than stored as a flag that
    means nothing.
    """
    permission_classes = [IsAuthenticated, IsSystemAdmin]

    def patch(self, request, pk):
        from core.permissions import office_parties_of

        user = User.objects.filter(pk=pk).select_related("role").first()
        if user is None:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

        value = request.data.get("is_office_coordinator")
        if not isinstance(value, bool):
            return Response(
                {"detail": "`is_office_coordinator` must be true or false."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if value and not office_parties_of(user):
            return Response(
                {"detail": "Only a member of ITSO, IERC, KTTO or RDCO can coordinate an office."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.is_office_coordinator = value
        user.save(update_fields=["is_office_coordinator"])
        create_audit_event(
            "ROLE_CHANGE", request.user,
            metadata={"target_user": user.email, "is_office_coordinator": value},
        )
        return Response(UserSerializer(user).data)


class LockUserView(APIView):
    """PATCH /users/<id>/lock/ -- lock or unlock an account."""
    permission_classes = [IsAuthenticated, IsAdmin]

    @transaction.atomic
    def patch(self, request, pk):
        user      = User.objects.select_for_update().get(pk=pk)
        if refused := _refuse_system_admin(user):
            return refused
        is_locked = request.data.get("is_locked")
        if is_locked is None:
            return Response({"detail": "is_locked is required."}, status=400)
        user.is_locked = bool(is_locked)
        user.save(update_fields=["is_locked"])
        if user.is_locked:
            end_all_sessions(user, SessionEndReason.LOCKED)
        event_type = "ACCOUNT_LOCKED" if user.is_locked else "ACCOUNT_UNLOCKED"

        create_audit_event(
            event_type, request.user,
            metadata={"target_user": user.email},
        )

        detail     = "Account locked." if user.is_locked else "Account unlocked."
        return Response({"detail": detail, "is_locked": user.is_locked})


class LockedUsersView(generics.ListAPIView):
    """
    Lists accounts that are locked.
    Combines manually locked accounts (is_locked=True) with any accounts
    that django-axes has flagged for repeated failed login attempts.
    """
    serializer_class   = UserSerializer
    permission_classes = [IsAuthenticated, IsAdmin]

    def get_queryset(self):
        from django.db.models import Q
        q = Q(is_locked=True)

        try:
            from axes.models import AccessAttempt
            axes_emails = AccessAttempt.objects.values_list("username", flat=True).distinct()
            q |= Q(email__in=axes_emails)
        except ImportError:
            pass   # axes not installed — fall back to manual locks only

        return User.objects.filter(q, deleted_at__isnull=True).select_related("role").distinct()


class UnlockUserView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request, pk):
        user = User.objects.get(pk=pk)
        if refused := _refuse_system_admin(user):
            return refused
        user.is_locked = False
        user.save(update_fields=["is_locked"])

        # Clear django-axes brute-force attempt records for this email
        try:
            from axes.models import AccessAttempt
            AccessAttempt.objects.filter(username=user.email).delete()
        except ImportError:
            pass

        create_audit_event(
            "ACCOUNT_UNLOCKED", request.user,
            metadata={"target_user": user.email},
        )
        return Response({"detail": "Account unlocked."})


class RoleRequestListView(generics.ListAPIView):
    """
    Student and Adviser role requests are reviewed by RDCO. This said "Django
    Admin only (is_staff=True)", which under the accounts/0005 seeding meant all
    four offices -- the comment described an intent the code did not have (IR-165).
    Staff accounts (RDCO, KTTO, ITSO, IERC) are managed directly by Admin via the admin panel.
    """
    serializer_class   = RoleRequestSerializer
    permission_classes = [IsAuthenticated, IsAdmin]
    # Verified accounts only (ADR-051 decision 22, IR-705).
    queryset           = (RoleRequest.objects.filter(status=RequestStatus.PENDING, user__is_verified=True)
                          .select_related("user", "requested_role")
                          # A fixed order, so "Load more" pages never skip or repeat a row (IR-1100).
                          .order_by("created_at", "pk"))


class RoleRequestDetailView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def patch(self, request, pk):
        # An unverified account's request is not found, so it can't be decided
        # (ADR-051 decision 22, IR-705).
        role_request = get_object_or_404(RoleRequest, pk=pk, user__is_verified=True)
        if refused := _refuse_system_admin(role_request.user):
            return refused
        action = request.data.get("action")  # "approve" or "decline"
        if action == "approve":
            # Approving gives the role, so it follows the same rule as giving one:
            # RDCO gives Student or Adviser only (ADR-051 §4, amended).
            refusal = role_change_refusal(request.user, role_request.user, role_request.requested_role)
            if refusal is not None:
                return _refused(refusal)
            approve_role_request(role_request, reviewed_by=request.user)
        elif action == "decline":
            decline_role_request(role_request, reviewed_by=request.user)
        return Response(RoleRequestSerializer(role_request).data)


# ---- Reference data views -----------------------------------------------

class CollegeListView(generics.ListAPIView):
    """Public — needed on the signup page before the user has a token."""
    serializer_class   = CollegeSerializer
    permission_classes = [AllowAny]
    pagination_class   = LargeResultsPagination
    queryset           = College.objects.all()


def _id_query_param(request, name):
    """The id in query parameter `name`, or None when it is absent or empty.

    Only 1 to 18 plain ASCII digits are accepted (IR-923), which holds every
    id a column can store. Anything else used to reach an integer lookup and
    answer 500, on routes anyone can call signed out; past 4,300 digits even
    int() refuses.
    """
    value = request.query_params.get(name)
    if not value:
        return None
    if not re.fullmatch(r"[0-9]{1,18}", value):
        raise ValidationError({name: ["Must be a whole number."]})
    return int(value)


class DepartmentListView(generics.ListAPIView):
    """Public — needed on the signup page before the user has a token."""
    serializer_class   = DepartmentSerializer
    permission_classes = [AllowAny]
    pagination_class   = LargeResultsPagination

    def get_queryset(self):
        qs = Department.objects.select_related("college")
        college_id = _id_query_param(self.request, "college")
        if college_id is not None:
            qs = qs.filter(college_id=college_id)
        return qs


class CourseListView(generics.ListAPIView):
    """Public — needed on the signup page before the user has a token."""
    serializer_class   = CourseSerializer
    permission_classes = [AllowAny]
    pagination_class   = LargeResultsPagination

    def get_queryset(self):
        qs = Course.objects.select_related("department")
        dept_id = _id_query_param(self.request, "department")
        if dept_id is not None:
            qs = qs.filter(department_id=dept_id)
        return qs


class ActiveSessionsView(APIView):
    """
    GET /users/sessions/
    Returns all non-expired, non-blacklisted JWT tokens — i.e. every session
    that could still be used to authenticate.  Admin only.
    """
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        from rest_framework_simplejwt.token_blacklist.models import OutstandingToken
        from django.utils import timezone

        sessions = (
            OutstandingToken.objects
            .filter(
                expires_at__gt=timezone.now(),
                blacklistedtoken__isnull=True,       # not yet revoked
            )
            .select_related("user")
            .order_by("-created_at")
        )

        data = [
            {
                "jti":        s.jti,
                "user_id":    s.user_id,
                "user_email": s.user.email           if s.user else None,
                "user_name":  s.user.get_full_name() if s.user else None,
                "created_at": s.created_at,
                "expires_at": s.expires_at,
            }
            for s in sessions
        ]
        return Response(data)


class RevokeSessionView(APIView):
    """
    DELETE /users/sessions/<jti>/
    Ends the session of a specific JWT, found by its JTI (JWT ID), so its access
    and refresh tokens are both refused on their next use.  Admin only.
    """
    permission_classes = [IsAuthenticated, IsAdmin]

    def delete(self, request, jti):
        from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

        try:
            token = OutstandingToken.objects.get(jti=jti)
        except OutstandingToken.DoesNotExist:
            return Response({"detail": "Session not found."}, status=404)
        if refused := _refuse_system_admin(token.user):
            return refused

        revoke_token(token)
        create_audit_event(
            "SESSION_REVOKE", request.user,
            metadata={"revoked_jti": jti, "user_id": token.user_id},
        )
        return Response({"detail": "Session revoked."})


class SystemSettingView(APIView):
    """
    GET or PATCH a single setting by key. The System Admin alone (IR-667,
    ADR-051 §3).

    A PATCH changes an existing key and never creates one, and a change is
    audited with its old and new value. Settings hold no secrets, so neither
    value is masked.
    """
    permission_classes = [IsAuthenticated, IsSystemAdmin]

    def get(self, request, key):
        setting = SystemSetting.objects.filter(key=key).first()
        if not setting:
            return Response({"detail": "Not found."}, status=404)
        return Response(SystemSettingSerializer(setting).data)

    def patch(self, request, key):
        value = request.data.get("value")
        if not isinstance(value, str):
            return Response({"value": ["A text value is required."]}, status=400)
        if too_long(value):
            return Response({"value": [too_long_message("A setting")]}, status=400)
        # A retention period is whole days, or blank to erase nothing (IR-794).
        if key in retention.setting_keys() and (error := retention.period_error(value)):
            return Response({"value": [error]}, status=400)
        with transaction.atomic():
            setting = SystemSetting.objects.select_for_update().filter(key=key).first()
            if not setting:
                return Response({"detail": "Not found."}, status=404)
            if setting.value != value:
                create_audit_event(
                    AuditEvent.SYSTEM_SETTING_CHANGED, request.user,
                    metadata={"key": key, "old_value": setting.value, "new_value": value},
                )
                setting.value      = value
                setting.updated_by = request.user
                setting.save()
        return Response(SystemSettingSerializer(setting).data)


class RetentionPreviewView(APIView):
    """
    GET /settings/<key>/erasure-preview/?days=N
    How many items the daily cleanup would erase now if retention setting `key`
    held `days` (IR-795). The System Admin alone, like the setting itself.

    Reads only: nothing is erased or saved. The Retention page asks this before
    saving a period, so it can say how much would go and ask first. A blank
    `days` erases nothing and previews as 0; one that isn't a positive whole
    number is refused with the same message the PATCH gives. A key that isn't a
    retention period is a 404.
    """
    permission_classes = [IsAuthenticated, IsSystemAdmin]

    def get(self, request, key):
        retention_type = retention.type_for_setting(key)
        if retention_type is None:
            return Response({"detail": "Not found."}, status=404)
        value = request.query_params.get("days")
        if value is None:
            return Response({"days": ["A period is required, or blank to erase nothing."]}, status=400)
        if error := retention.period_error(value):
            return Response({"days": [error]}, status=400)
        count = retention.preview(retention_type, value)
        if count is None:
            return Response({"detail": "This kind of data can't be counted in advance."}, status=501)
        return Response({"key": key, "days": retention.parse_period(value), "count": count})


# ---- Account deletion (ADR-051 §8-§12, IR-785) ----------------------------

def _deletion_refused(refused):
    body = {"detail": refused.detail}
    if refused.blockers:
        body["blockers"] = [b.as_dict() for b in refused.blockers]
    return Response(body, status=refused.status)


class MyDeletionRequestView(APIView):
    """
    GET    /users/me/deletion-request/  the caller's latest request, or null
    POST   /users/me/deletion-request/  ask for the caller's account to be deleted
    DELETE /users/me/deletion-request/  cancel the pending one

    Only ever the caller's own account, so there is no object to look up.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from .models import AccountDeletionRequest
        from .serializers import MyDeletionRequestSerializer

        latest = AccountDeletionRequest.objects.filter(user=request.user).order_by("-created_at", "-pk").first()
        return Response({"request": MyDeletionRequestSerializer(latest).data if latest else None})

    def post(self, request):
        from .deletion import service
        from .serializers import MyDeletionRequestSerializer

        try:
            made = service.request_deletion(request.user)
        except service.Refused as refused:
            return _deletion_refused(refused)
        return Response({"request": MyDeletionRequestSerializer(made).data}, status=status.HTTP_201_CREATED)

    def delete(self, request):
        from .deletion import service
        from .serializers import MyDeletionRequestSerializer

        try:
            cancelled = service.cancel_deletion(request.user)
        except service.Refused as refused:
            return _deletion_refused(refused)
        return Response({"request": MyDeletionRequestSerializer(cancelled).data})


class AccountDeletionRequestListView(generics.ListAPIView):
    """GET /users/deletion-requests/ -- pending requests, each with its blockers. System Admin only."""
    permission_classes = [IsAuthenticated, IsSystemAdmin]
    pagination_class   = LargeResultsPagination

    def get_serializer_class(self):
        from .serializers import AccountDeletionRequestSerializer
        return AccountDeletionRequestSerializer

    def get_queryset(self):
        from .models import AccountDeletionRequest
        return (
            AccountDeletionRequest.objects.filter(status=RequestStatus.PENDING)
            .select_related("user", "user__role").order_by("created_at", "pk")
        )


class AccountDeletionDecisionView(APIView):
    """
    POST /users/deletion-requests/<id>/confirm/
    POST /users/deletion-requests/<id>/reject/  {"reason": "..."}

    System Admin only, never on their own request. A request no longer pending
    gets 409, and confirmation is refused with its blockers while any remain.
    """
    permission_classes = [IsAuthenticated, IsSystemAdmin]
    action = None

    def post(self, request, pk):
        from .deletion import service
        from .serializers import AccountDeletionRequestSerializer

        try:
            if self.action == "confirm":
                decided = service.confirm_deletion(pk, request.user)
            else:
                decided = service.reject_deletion(pk, request.user, request.data.get("reason"))
        except service.Refused as refused:
            return _deletion_refused(refused)
        return Response(AccountDeletionRequestSerializer(decided, context={"request": request}).data)
