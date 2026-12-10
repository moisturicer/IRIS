from django.urls import path
from apps.accounts import views
from apps.accounts.recovery import views as recovery

urlpatterns = [
    path("registration-policy/", views.RegistrationPolicyView.as_view(), name="auth-registration-policy"),
    path("register/",             views.RegisterView.as_view(),       name="auth-register"),
    path("login/",                views.LoginView.as_view(),          name="auth-login"),
    # ADR-054 (IR-789): the data notice and a person's answer to it. Both stay
    # reachable while the current notice is unanswered (`notice.ALLOWED_WHILE_UNANSWERED`).
    path("notice/",               views.CurrentNoticeView.as_view(),  name="notice-current"),
    path("notice/answer/",        views.AnswerNoticeView.as_view(),   name="notice-answer"),
    # IR-799: RDCO publishes a new version by pasting it; RDCO and the System
    # Admin read the history. Both stay behind the sign-in block.
    path("notice/versions/",        views.NoticeVersionsView.as_view(), name="notice-versions"),
    path("notice/versions/impact/", views.NoticeImpactView.as_view(),   name="notice-impact"),
    path("notice/draft/",           views.NoticeDraftView.as_view(),    name="notice-draft"),
    path("logout/",               views.LogoutView.as_view(),         name="auth-logout"),
    # ADR-072: the refresh token comes from its HttpOnly cookie, never the body.
    path("token/refresh/",        views.RefreshView.as_view(),        name="token-refresh"),
    # Retired by IR-643 (ADR-045 §8): both answer only "invalid link", so a
    # link emailed before single-use verification, or a cached page, verifies
    # no one and points to a new email.
    path("activate/",             views.ActivateConfirmView.as_view(), name="auth-activate-confirm"),
    path("activate/<uidb64>/<token>/", views.ActivateView.as_view(), name="auth-activate"),
    path("password/change/",      views.ChangePasswordView.as_view(), name="password-change"),
    # ADR-045 (IR-642): anonymous, JSON only, one fixed answer per outcome.
    path("password/reset/request/", recovery.PasswordResetRequestView.as_view(), name="password-reset-request"),
    path("password/reset/confirm/", recovery.PasswordResetConfirmView.as_view(), name="password-reset-confirm"),
    # ADR-045 (IR-643): the same contract for verifying an email address.
    path("verification/resend/",  recovery.VerificationResendView.as_view(),  name="verification-resend"),
    path("verification/confirm/", recovery.VerificationConfirmView.as_view(), name="verification-confirm"),
]
