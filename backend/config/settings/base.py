from pathlib import Path
from datetime import timedelta
import re

from celery.schedules import crontab
from corsheaders.defaults import default_headers
from decouple import UndefinedValueError, config
from django.core.exceptions import ImproperlyConfigured

from .dotenv import restrict_dotenv
from .validation import missing_required, non_blank, positive_whole_number, recovery_problems

restrict_dotenv(config)

BASE_DIR = Path(__file__).resolve().parent.parent.parent

def csv_list(value):
    """A comma-separated environment variable as a list, blanks dropped.

    ``"".split(",")`` is ``[""]`` — one blank entry, which reads as configured
    everywhere it is checked for emptiness. Everything list-shaped here goes
    through this instead.
    """
    return list(non_blank(str(value).split(",")))

def required(name, cast=str):
    """Read a mandatory setting, or refuse to start (IR-154).

    CLAUDE.md's Environment and secrets rule: the app fails to start on a
    missing required secret rather than defaulting silently. A default is what
    turns a forgotten variable into a deployment running on the credential that
    was committed to the repository — which is the bug this ticket exists to
    close, not a convenience worth keeping.
    """
    try:
        value = config(name, cast=cast)
    except UndefinedValueError:
        value = None

    if missing_required({name: value}):
        raise ImproperlyConfigured(
            f"{name} is not set. It has no default: see backend/.env.example "
            "for every variable this deployment must supply."
        )
    return value

SECRET_KEY = required("SECRET_KEY")
DEBUG = config("DEBUG", default=False, cast=bool)
ALLOWED_HOSTS = config("ALLOWED_HOSTS", default="localhost", cast=csv_list)

# ---- Apps ---------------------------------------------------------------

DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",  # for SearchVectorField
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "django_filters",
    "axes",
    "pgvector",
]

LOCAL_APPS = [
    "apps.accounts",
    "apps.records",
    "apps.reviews",
    "apps.documents",
    "apps.publication",
    "apps.notifications",
    "apps.audit",
    "apps.ai",
    "apps.opportunities",
    "apps.library",
    "apps.live",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

# ---- Middleware ----------------------------------------------------------

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "core.middleware.ContentSecurityPolicyMiddleware",
    "core.middleware.ApiResponseHeadersMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# ---- Database -----------------------------------------------------------

# The three credential components have no defaults on purpose (IR-154). The
# defaults they replace were credential literals in the repository, and they
# were live: both Compose files provisioned Postgres with exactly those
# values, so a deployment that forgot to set them did not fail — it connected.
# HOST and PORT keep defaults because neither is a credential and
# localhost:5432 is the right guess when running outside Compose.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": required("DB_NAME"),
        "USER": required("DB_USER"),
        "PASSWORD": required("DB_PASSWORD"),
        "HOST": config("DB_HOST", default="localhost"),
        "PORT": config("DB_PORT", default="5432"),
    }
}
# IR-545 (ADR-041): the same database on its own connection. A provider
# reservation must commit the moment it is made -- even when its caller is
# inside a transaction (a queued run writing its Turn embeds the answer) --
# or no other process sees it, and the campaign row's lock is held for the
# length of a vendor call. Only `apps.ai.admission` uses this alias.
DATABASES["admission"] = {**DATABASES["default"], "TEST": {"MIRROR": "default"}}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---- Auth ---------------------------------------------------------------

AUTH_USER_MODEL = "accounts.User"

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]

# ASVS Level 1 (IR-819): 12 to 128 characters, not common, not breached, not
# all digits. Registration, change and reset all apply this list.
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},
    {"NAME": "apps.accounts.password_validation.MaximumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "apps.accounts.password_validation.BreachedPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ---- REST Framework -----------------------------------------------------

def throttle_rate(name, default):
    """Read a positive DRF rate, rejecting typos before serving requests."""
    value = config(name, default=default)
    if not re.fullmatch(r"[1-9][0-9]*/(s|sec|second|m|min|minute|h|hour|d|day)", value):
        raise ImproperlyConfigured(
            f"{name} must be a positive rate such as '100/day' or '60/hour'; "
            "see backend/.env.example."
        )
    return value

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        # simplejwt's, plus the 30-minute inactivity rule (IR-166).
        "apps.accounts.authentication.IdleAwareJWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "core.pagination.StandardResultsPagination",
    "PAGE_SIZE": 20,
    # Soft limits (IR-999): every budget below but the export and the
    # overview has a per-minute `_burst` a person can reach, whose refusal
    # clears in under a minute, and a daily backstop only a script reaches.
    "DEFAULT_THROTTLE_CLASSES": [
        "core.throttling.AnonBurstThrottle",
        "rest_framework.throttling.AnonRateThrottle",
        "core.throttling.UserBurstThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon_burst": throttle_rate("API_THROTTLE_ANON_BURST", "180/minute"),
        "anon": throttle_rate("API_THROTTLE_ANON", "30000/day"),
        "user_burst": throttle_rate("API_THROTTLE_USER_BURST", "180/minute"),
        "user": throttle_rate("API_THROTTLE_USER", "75000/day"),
        "ai_query_burst": throttle_rate("API_THROTTLE_AI_QUERY_BURST", "15/minute"),
        "ai_query": throttle_rate("API_THROTTLE_AI_QUERY", "750/day"),
        # A person's own data download (IR-786): per signed-in person, because each
        # one reads a whole account and is audited.
        "personal_data_export": throttle_rate("API_THROTTLE_DATA_EXPORT", "5/hour"),
        # Per client address (IR-661). A campus shares one, so these allow a
        # class signing in together; the lockout still answers per account and address.
        "auth_login_burst": throttle_rate("API_THROTTLE_LOGIN_BURST", "120/minute"),
        "auth_login": throttle_rate("API_THROTTLE_LOGIN", "3000/day"),
        "auth_register_burst": throttle_rate("API_THROTTLE_REGISTER_BURST", "60/minute"),
        "auth_register": throttle_rate("API_THROTTLE_REGISTER", "750/day"),
        # A page view reads a cached overview and polls while one is made: a
        # request budget of its own, so browsing never spends Ask IRIS's (IR-569).
        "ai_overview": "600/hour",
        # Posting a Comment on a published paper (IR-690); reading, editing and
        # deleting spend nothing.
        "public_comment_burst": throttle_rate("API_THROTTLE_COMMENT_BURST", "10/minute"),
        "public_comment": throttle_rate("API_THROTTLE_COMMENT", "200/day"),
        # The runtime edge's grant check runs once per Ask IRIS request, and a
        # live answer polls about once a second (IR-957).
        "ai_runtime_edge": throttle_rate("API_THROTTLE_AI_RUNTIME_EDGE", "10000/hour"),
        # Images attached to a question, each scanned and drawn again (IR-1444, ADR-080).
        "ai_attachment": throttle_rate("API_THROTTLE_AI_ATTACHMENT", "60/hour"),
        # Ideas and Proposals sent to UniLink: each is several paid model calls (IR-1454).
        "unilink_submission": throttle_rate("API_THROTTLE_UNILINK", "10/hour"),
        "unilink_submission_day": throttle_rate("API_THROTTLE_UNILINK_DAY", "30/day"),
    },
}

# ---- JWT ----------------------------------------------------------------

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(
        minutes=config("JWT_ACCESS_TOKEN_LIFETIME_MINUTES", default=30, cast=int)
    ),
    "REFRESH_TOKEN_LIFETIME": timedelta(
        days=config("JWT_REFRESH_TOKEN_LIFETIME_DAYS", default=7, cast=int)
    ),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
    # Refuses a refresh for a session idle past the limit below (IR-166).
    "TOKEN_REFRESH_SERIALIZER": "apps.accounts.authentication.IdleAwareTokenRefreshSerializer",
}

# NFR-S2: a session ends after this long with no user activity, independent of
# the token lifetimes above (IR-166, apps/accounts/sessions.py). The interface
# signs itself out on the same figure: frontend/src/lib/activity.ts.
SESSION_IDLE_TIMEOUT_MINUTES = config("SESSION_IDLE_TIMEOUT_MINUTES", default=30, cast=int)
# ADR-072: "Keep me signed in" lasts this many days from sign-in, outside the
# idle rule. The refresh token travels only in this HttpOnly cookie, scoped to
# the auth endpoints; Secure everywhere except DEBUG's plain-http localhost.
REMEMBERED_SESSION_DAYS = config("REMEMBERED_SESSION_DAYS", default=30, cast=int)
REFRESH_COOKIE_NAME = "iris_refresh"
REFRESH_COOKIE_PATH = "/api/v1/auth/"
REFRESH_COOKIE_SECURE = config("REFRESH_COOKIE_SECURE", default=not DEBUG, cast=bool)

# ---- Browser security headers (IR-663, ASVS 14.4.3/4/6/7) ----------------
#
# Every response Django serves: the API, the admin, and WhiteNoise's static
# files. The single-page app itself is served by nginx, which sends its own
# copy from frontend/security-headers.conf. The first three are Django's
# defaults, set here so a change to them is a visible decision.
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
# frame-ancestors denies framing in the enforced CSP; this covers browsers that
# predate it.
X_FRAME_OPTIONS = "DENY"

# Django renders no page but the admin, which loads only its own static files.
# JSON is never rendered, so `default-src 'none'` costs the API nothing.
CONTENT_SECURITY_POLICY = "; ".join([
    "default-src 'none'",
    "script-src 'self'",
    "style-src 'self'",
    "img-src 'self' data:",
    "font-src 'self'",
    "connect-src 'self'",
    "object-src 'none'",
    "base-uri 'none'",
    "form-action 'self'",
    "frame-ancestors 'none'",
])
# Enforced since IR-823, after the walk-through (e2e/specs/08-csp-walkthrough.spec.ts)
# found no violation on 66 screens, the Django admin included. Changing it is a reviewed
# change to this line and to frontend/security-headers.conf, never an
# environment variable. development.py keeps it report-only.
CONTENT_SECURITY_POLICY_REPORT_ONLY = False

# ---- CORS ---------------------------------------------------------------

FRONTEND_URL = config("FRONTEND_URL", default="http://localhost:5173")

# How long an approved download request lets its requester download (ADR-048).
DOWNLOAD_GRANT_DAYS = config("DOWNLOAD_GRANT_DAYS", default=30, cast=int)

# An explicit allowlist, always — there is no "allow all" switch in any
# settings module, and production.py refuses to start if one reappears.
# CORS_ALLOW_CREDENTIALS below is why: with credentials enabled, a wildcard
# origin lets any site make authenticated requests on a logged-in user's
# behalf. Defaults to the single configured frontend origin; set
# CORS_ALLOWED_ORIGINS when a deployment serves more than one.
CORS_ALLOWED_ORIGINS = config(
    "CORS_ALLOWED_ORIGINS", default=FRONTEND_URL, cast=csv_list
)
CORS_ALLOW_CREDENTIALS = True
# The interface reports the user's idle time on every request (IR-166), and
# marks refresh and logout as its own (`X-IRIS-Auth`, ADR-072); a cross-origin
# deployment's preflight refuses any header not listed here. Origins stay the
# allowlist above, so a page on any other origin still can't send either.
CORS_ALLOW_HEADERS = (*default_headers, "x-iris-idle-seconds", "x-iris-auth")

# ---- Email --------------------------------------------------------------

EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = config("EMAIL_HOST", default="smtp.gmail.com")
EMAIL_PORT = config("EMAIL_PORT", default=587, cast=int)
EMAIL_TIMEOUT = 30  # Bounded below the recovery worker's 120-second sending lease.
EMAIL_USE_TLS = config("EMAIL_USE_TLS", default=True, cast=bool)
EMAIL_HOST_USER = config("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD", default="")
DEFAULT_FROM_EMAIL = EMAIL_HOST_USER

# ---- Celery -------------------------------------------------------------

# Both Compose files have set REDIS_URL on every backend service since the
# stack was written, and until IR-132 nothing in Django read it -- the same
# shape as the EXTRACTION_TIMEOUT the compose comments record as declared and
# unread. The rate limiter needs a raw client (atomic INCR plus an expiry,
# which django.core.cache cannot express), so it is a real setting now.
REDIS_URL = config("REDIS_URL", default="redis://localhost:6379/0")

CELERY_BROKER_URL = config("CELERY_BROKER_URL", default="redis://localhost:6379/0")
CELERY_RESULT_BACKEND = config("CELERY_RESULT_BACKEND", default="redis://localhost:6379/0")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"

# IR-164: without this, every task publishes to Celery's own implicit
# "celery" queue, which none of docker-compose.yml's three workers consume
# (they run `-Q default` / `-Q extraction` / `-Q embedding`) -- so nothing
# dispatched is ever picked up. CELERY_TASK_DEFAULT_QUEUE catches any task
# with no explicit route below, present or future, and lands it on the
# worker with no special dependencies. Tasks with a real dependency (the
# extraction vendor, the embedding vendor) are routed to the workers built
# for them.
#
# IR-240: an unrouted extractor task once ran on `default`, which lacked the
# extractor's configuration, and broke the manuscript path in every Docker
# deployment while the suite stayed green. **Every task that reaches an
# extractor belongs on `extraction`** -- apps/ai/tests/test_celery_routing.py
# derives that set from the source and enforces it.
CELERY_TASK_DEFAULT_QUEUE = "default"
CELERY_TASK_ROUTES = {
    "apps.documents.tasks.extract_pdf_text": {"queue": "extraction"},
    "apps.documents.tasks.extract_manuscript_text": {"queue": "extraction"},
    # IR-1241: Discover's first-page image, drawn in the PDF sandbox.
    "apps.records.tasks.draw_first_page": {"queue": "extraction"},
    "apps.ai.tasks.embed_record": {"queue": "embedding"},
    "apps.ai.tasks.embed_chunk_set": {"queue": "embedding"},
    "apps.ai.tasks.index_record": {"queue": "embedding"},
    # IR-752: one bounded slice of a pending Embedding Space build.
    "apps.ai.tasks.build_embedding_space": {"queue": "embedding"},
    "apps.ai.tasks.generate_record_overview": {"queue": "embedding"},
    "apps.ai.tasks.generate_paper_brief": {"queue": "embedding"},
    # IR-1454: UniLink reads an idea and finds its matches.
    "apps.ai.tasks.run_unilink_submission": {"queue": "embedding"},
    "apps.ai.tasks.index_work_profile": {"queue": "embedding"},
    "apps.ai.tasks.match_open_proposal": {"queue": "embedding"},
    # IR-1455: UniLink reads one open proposal or published paper.
    "apps.ai.tasks.build_work_profile": {"queue": "embedding"},
    # IR-466: its own concurrency-1 worker, apart from reader work.
}

# The `celery-beat` service's entries. **Every hour here is Manila's**: Celery's
# clock is CELERY_TIMEZONE, set to TIME_ZONE below (IR-1019). Two entries once
# converted Manila to UTC by hand and ran 8 hours early.
# Each reminder task asks the database what
# is owed, so the schedule of reminders lives in data and a missed tick is
# caught up by the next one. Deadlines are ADR-043 §8 (IR-620): hourly, on `default`.
CELERY_BEAT_SCHEDULE = {
    "deadline-notifications": {
        "task": "apps.reviews.tasks.send_deadline_notifications",
        "schedule": crontab(minute=0),
    },
    # ADR-052 §9 (IR-814): embargo review reminders, daily at 08:00 Manila.
    "embargo-reminders": {
        "task": "apps.records.tasks.send_embargo_reminders",
        "schedule": crontab(hour=8, minute=0),
    },
    # ADR-051 decision 19 (IR-794): erase personal data past the periods the System
    # Admin set, daily at 03:00 Manila. Each type's period is a system setting, and
    # a blank one erases nothing.
    "retention-cleanup": {
        "task": "apps.audit.tasks.erase_expired_personal_data",
        "schedule": crontab(hour=3, minute=0),
    },
    # ADR-051 decision 24 (IR-705): remove unverified registrations older than
    # UNVERIFIED_REGISTRATION_DAYS, daily at 03:00 Manila.
    "unverified-registrations": {
        "task": "apps.accounts.tasks.expire_unverified_registrations",
        "schedule": crontab(hour=3, minute=0),
    },
    # ADR-050 decision 9, amended (IR-762): delete Call requests whose paper
    # deadline has passed, daily at 00:15 Manila, just after the deadline day ends.
    "lapsed-call-requests": {
        "task": "apps.opportunities.tasks.remove_lapsed_requests",
        "schedule": crontab(hour=0, minute=15),
    },
    # ADR-080 decision 7 (IR-1444): delete images attached but never sent, a day after upload.
    "unsent-chat-attachments": {
        "task": "apps.ai.tasks.delete_unsent_attachments",
        "schedule": crontab(minute=20),
    },
    # IR-1454: end UniLink runs whose worker died.
    "stuck-unilink-runs": {
        "task": "apps.ai.tasks.expire_stuck_unilink_runs",
        "schedule": crontab(minute="*/10"),
    },
    # IR-1454: the safety net under forgetting a closed Proposal or paper at once.
    "closed-unilink-records": {
        "task": "apps.ai.tasks.forget_closed_unilink_records",
        "schedule": crontab(minute="5-59/10"),
    },
    # ADR-045 §6 (IR-642): the safety net under on-commit enqueueing. It
    # re-enqueues recovery mail whose broker message was lost, schedules due
    # retries, expires stale intents and purges terminal records. Its interval
    # is RECOVERY_DISPATCH_INTERVAL_SECONDS, read where that setting is
    # defined further down.
    "recovery-dispatch": {
        "task": "apps.accounts.recovery.tasks.dispatch_recovery_intents",
        "schedule": 30.0,
    },
}

# ---- Static / Media -----------------------------------------------------

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# ---- Workflow (ADR-002, ADR-004, ADR-005) --------------------------------

# The per-instance workflow table. `apps.records.lifecycle.load_table()` reads
# `STAGES` and `TRANSITIONS` from here; both are absent by default, so CIT-U's
# table in that module is used unchanged.
#
# `RESUBMISSION_POLICY` is ADR-004's experimental control (IR-137):
# `clearance_aware` preserves every non-declining office's completed review and
# is the contribution; `restart_all` resets them all, and exists so the claim
# can be measured against something instead of asserted.
#
# **This is deployment configuration and must stay that way.** ADR-004 makes it
# a hard operational rule: the comparison arm runs on a dedicated, short-lived
# evaluation instance, never on a customer's production one, because a policy
# that resets clearances would destroy live reviewers' completed work. It has no
# endpoint and no serializer field, and `apps/records/test_lifecycle.py` fails
# if any module outside a short allowlist so much as names it.
#
# The value is validated by `RecordsConfig.ready()`, so an unrecognised one
# stops the app at startup instead of defaulting — a silent fallback would run
# the evaluation on the production arm and say nothing. The spec's own upper-case
# spelling (`RESTART_ALL`) is accepted.
WORKFLOW_TABLE = {
    "RESUBMISSION_POLICY": config("RESUBMISSION_POLICY", default="clearance_aware"),
}

# ---- Logging -------------------------------------------------------------

# Until IR-137 there was no LOGGING at all, so the root logger sat at its
# default WARNING with no handlers and every `logger.info` in `apps/` was
# discarded. That made ADR-004's "record which policy was active for each
# evaluation run" false in practice: the line was written and thrown away.
#
# Deliberately minimal. Root stays at WARNING so Django's own noise is
# unchanged; only `apps.*` is lifted to INFO, and `disable_existing_loggers`
# is False so Django's default loggers survive. `apps/records/test_lifecycle.py`
# asserts INFO really is enabled, because this failing silently is exactly how
# it went unnoticed the first time.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"recovery_redaction": {"()": "core.logging.RecoveryRedaction"}},
    "formatters": {
        "standard": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "standard",
                    "filters": ["recovery_redaction"]},
    },
    "root": {"handlers": ["console"], "level": "WARNING"},
    "loggers": {
        "django.request": {"handlers": ["console"], "level": "WARNING", "propagate": False},
        "django.server": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "uvicorn.access": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "apps": {
            "handlers": ["console"],
            "level": config("APP_LOG_LEVEL", default="INFO"),
            "propagate": False,
        },
    },
}

# ---- AI -----------------------------------------------------------------

# ---- Cache (IR-132) ------------------------------------------------------
#
# Absent until now: Celery and Redis were configured, but Django itself had no
# CACHES at all, so `django.core.cache` fell back to the local-memory backend
# -- per process. That is the same defect the rate limiter is built to avoid:
# correct with one process, wrong with four.
#
# Django 5 ships a Redis backend, so this needs no extra dependency. The same
# Redis as Celery, on a different database number, so flushing a queue cannot
# take the query-embedding cache with it.
REDIS_CACHE_URL = config("REDIS_CACHE_URL", default="redis://localhost:6379/1")

# ADR-073 (IR-1213): live-update hints, published on commit and streamed per tab
# through one Redis subscription per process. The test harness turns publishing
# off (CI has no Redis); pages then simply refetch on focus.
LIVE_ENABLED = config("LIVE_ENABLED", default=True, cast=bool)
LIVE_REDIS_URL = config("LIVE_REDIS_URL", default=REDIS_URL)

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_CACHE_URL,
        "KEY_PREFIX": "iris",
        # A query embedding is valid for as long as the embedding space is,
        # which is far longer than a day -- but an unbounded cache is a slow
        # memory leak, and the space id is in the key, so an expired entry is
        # recomputed rather than wrong.
        "TIMEOUT": config("CACHE_TIMEOUT_SECONDS", default=86_400, cast=int),
    }
}

# The vendor account's per-minute token budget, divided between the ingestion
# and query lanes by `apps.ai.resilience.rate_limit`. The query lane is given
# the larger share because a person is waiting on it (ADR-015).
AI_RATE_LIMIT_TOKENS_PER_MINUTE = config(
    "AI_RATE_LIMIT_TOKENS_PER_MINUTE", default=1_000_000, cast=int
)

# ---- Inference provider (ADR-036) ---------------------------------------
#
# Groq in development, OpenRouter in production, and the switch is these three
# values -- no second adapter. Every vendor worth using here speaks the OpenAI
# chat-completions format, so `OpenAICompatibleAdapter` covers Groq,
# OpenRouter, OpenAI, Together, vLLM and Ollama alike.
#
# Anthropic is deliberately absent: it was chosen in an import statement rather
# than a decision record, was never declared as a dependency, and silently
# degraded every environment to extractive answers. ADR-036 supersedes it.
#
# No default key and no local fallback -- the adapter raises rather than
# degrading to a mock, which is the failure ADR-036 records the previous
# provider factory for.
LLM_BASE_URL  = config("LLM_BASE_URL", default="https://api.groq.com/openai/v1")
LLM_API_KEY   = config("LLM_API_KEY", default="")
LLM_MODEL     = config("LLM_MODEL", default="openai/gpt-oss-120b")
# Grounded answering is extraction from supplied sources, not composition. A
# higher temperature buys variety nobody asked for and invites invention.
LLM_TEMPERATURE = config("LLM_TEMPERATURE", default=0.1, cast=float)

# Ragas, the second answer grader (IR-1428, ADR-079 §5). Offline evaluation
# only: its own key, with a vendor-side spending limit, never LLM_API_KEY.
RAGAS_BASE_URL = config("RAGAS_BASE_URL", default="https://openrouter.ai/api/v1")
RAGAS_API_KEY = config("RAGAS_API_KEY", default="")
RAGAS_MODEL = config("RAGAS_MODEL", default="")
# Seconds before one model call is abandoned when no run deadline is shorter
# (IR-511). A timeout is a transient failure: retry and the breaker apply.
LLM_TIMEOUT_SECONDS = config("LLM_TIMEOUT_SECONDS", default=120.0, cast=float)
# Unset by default -- a Groq/openai/gpt-oss-120b extension ("low"/"medium"/
# "high") the openai SDK does not type, sent only when configured (IR-325).
# Requesting it also requests include_reasoning, so a reasoning model's
# thinking streams on its own delta.reasoning channel rather than interleaved
# into delta.content. A vendor that doesn't recognise it ignores it.
LLM_REASONING_EFFORT = config("LLM_REASONING_EFFORT", default="")

# The LLM_FALLBACK_* second vendor IR-321 added is deleted, not disabled
# (IR-385). ADR-008 rejected a second vendor by name, and ADR-036 chooses the
# vendor per Inference task; what replaces it is LLM_<TASK>_FALLBACK_MODELS
# below -- an ordered model list on the account a task already uses. Setting
# any LLM_FALLBACK_* variable now refuses startup, which is deliberate: the
# value it carries is a second vendor's key.

# ---- Inference tasks and Profiles (IR-378, ADR-036 §Amendment) -----------
#
# One Profile per Inference task: vendor, model, ordered same-vendor fallback
# models, and whether its Reasoning is shown. The vendor is chosen per task,
# not per environment -- so `resolve` can sit on Groq while `answer` uses
# OpenRouter. Resolved by apps.ai.inference.profiles; VENDOR accepts "groq"
# or "openrouter" and nothing else.
#
# Empty means "inherit": `answer` falls back to the flat LLM_* keys above, so
# a deployment that sets none of these behaves exactly as it does today. The
# other three tasks are simply off until given a model, which is how a
# Groq-only developer runs IRIS with one key.
#
# FALLBACK_MODELS is a comma-separated list of models at the SAME vendor
# account (ADR-008 §Amendment); a second vendor is not a fallback.
#
# PROVIDER_ONLY (IR-489) is a comma-separated allow-list of OpenRouter
# provider slugs, sent as provider.only, so no unvetted (e.g. China-hosted,
# IR-485 #6) provider serves the task. OpenRouter only; elsewhere it refuses
# startup. OpenRouter answers require a nonempty pin; other tasks may leave
# it empty for any provider that passes data_collection: deny. A fallback
# answer chain uses PROVIDER_PINS instead, one endpoint list per model.
LLM_ANSWER_VENDOR   = config("LLM_ANSWER_VENDOR", default="")
LLM_ANSWER_BASE_URL = config("LLM_ANSWER_BASE_URL", default="")
LLM_ANSWER_API_KEY  = config("LLM_ANSWER_API_KEY", default="")
LLM_ANSWER_MODEL    = config("LLM_ANSWER_MODEL", default="")
LLM_ANSWER_FALLBACK_MODELS = config("LLM_ANSWER_FALLBACK_MODELS", default="")
# Reasoning is shown for `answer` alone: it is the only task with a reader
# watching it work. The others cost less without it.
LLM_ANSWER_REASONING = config("LLM_ANSWER_REASONING", default=True, cast=bool)
LLM_ANSWER_PROVIDER_ONLY = config("LLM_ANSWER_PROVIDER_ONLY", default="")
LLM_ANSWER_PROVIDER_PINS = config("LLM_ANSWER_PROVIDER_PINS", default="")
# Verified model context windows for full-paper briefs. Unknown windows refuse
# brief generation; answer requests retain their existing behavior.
LLM_ANSWER_CONTEXT_WINDOWS = config("LLM_ANSWER_CONTEXT_WINDOWS", default="")

# Question resolution runs here as of IR-383, and the old LLM_RESOLUTION_MODEL
# namespace is gone -- the contradiction recorded here is resolved, not
# reconciled silently. Unlike the other per-task blocks this one ships a model:
# resolution has shipped since IR-296 over the flat vendor account, so a
# deployment that configures nothing keeps getting it. The default is checked
# against the vendor -- the previous one, `llama-3.1-8b-instant`, was
# withdrawn and 404s, which is the bug this ticket fixes.
LLM_RESOLVE_VENDOR   = config("LLM_RESOLVE_VENDOR", default="")
LLM_RESOLVE_BASE_URL = config("LLM_RESOLVE_BASE_URL", default="")
LLM_RESOLVE_API_KEY  = config("LLM_RESOLVE_API_KEY", default="")
LLM_RESOLVE_MODEL    = config("LLM_RESOLVE_MODEL", default="openai/gpt-oss-20b")
LLM_RESOLVE_FALLBACK_MODELS = config("LLM_RESOLVE_FALLBACK_MODELS", default="")
LLM_RESOLVE_REASONING = config("LLM_RESOLVE_REASONING", default=False, cast=bool)
LLM_RESOLVE_PROVIDER_ONLY = config("LLM_RESOLVE_PROVIDER_ONLY", default="")
LLM_RESOLVE_PROVIDER_PINS = config("LLM_RESOLVE_PROVIDER_PINS", default="")

# IR-514: route inherits resolve's model/account until explicitly configured.
LLM_PLAN_VENDOR = config("LLM_PLAN_VENDOR", default="")
LLM_PLAN_BASE_URL = config("LLM_PLAN_BASE_URL", default="")
LLM_PLAN_API_KEY = config("LLM_PLAN_API_KEY", default="")
LLM_PLAN_MODEL = config("LLM_PLAN_MODEL", default="")
LLM_PLAN_FALLBACK_MODELS = config("LLM_PLAN_FALLBACK_MODELS", default="")
LLM_PLAN_REASONING = config("LLM_PLAN_REASONING", default=False, cast=bool)
LLM_PLAN_PROVIDER_ONLY = config("LLM_PLAN_PROVIDER_ONLY", default="")
LLM_PLAN_PROVIDER_PINS = config("LLM_PLAN_PROVIDER_PINS", default="")

# IR-501: independent, off until a screening model/account is configured.
LLM_SCREEN_VENDOR = config("LLM_SCREEN_VENDOR", default="")
LLM_SCREEN_BASE_URL = config("LLM_SCREEN_BASE_URL", default="")
LLM_SCREEN_API_KEY = config("LLM_SCREEN_API_KEY", default="")
LLM_SCREEN_MODEL = config("LLM_SCREEN_MODEL", default="")
LLM_SCREEN_FALLBACK_MODELS = config("LLM_SCREEN_FALLBACK_MODELS", default="")
LLM_SCREEN_REASONING = config("LLM_SCREEN_REASONING", default=False, cast=bool)
LLM_SCREEN_PROVIDER_ONLY = config("LLM_SCREEN_PROVIDER_ONLY", default="")
LLM_SCREEN_PROVIDER_PINS = config("LLM_SCREEN_PROVIDER_PINS", default="")
# The Novelty check's "close" (IR-312, ADR-029 amendment item 7): the cosine
# similarity at which published work is shown on a Proposal as related
# research. UNTUNED -- the AI track sets it against real proposals once
# indexing is unblocked (IR-250).
AI_NOVELTY_MIN_SIMILARITY = config("AI_NOVELTY_MIN_SIMILARITY", default=0.70, cast=float)

LLM_ROUTE_VENDOR = config("LLM_ROUTE_VENDOR", default="")
LLM_ROUTE_BASE_URL = config("LLM_ROUTE_BASE_URL", default="")
LLM_ROUTE_API_KEY = config("LLM_ROUTE_API_KEY", default="")
LLM_ROUTE_MODEL = config("LLM_ROUTE_MODEL", default="")
LLM_ROUTE_FALLBACK_MODELS = config("LLM_ROUTE_FALLBACK_MODELS", default="")
LLM_ROUTE_REASONING = config("LLM_ROUTE_REASONING", default=False, cast=bool)
LLM_ROUTE_PROVIDER_ONLY = config("LLM_ROUTE_PROVIDER_ONLY", default="")
LLM_ROUTE_PROVIDER_PINS = config("LLM_ROUTE_PROVIDER_PINS", default="")

# Replaying Django questions asked before IR-957, which no longer answers: how
# long past its deadline an unfinished run waits before a reader expires it.
AI_DURABLE_ASK_STALE_SECONDS = config("AI_DURABLE_ASK_STALE_SECONDS", default=30, cast=int)
# How often a following stream checks the journal for new events.
AI_DURABLE_ASK_POLL_SECONDS = config("AI_DURABLE_ASK_POLL_SECONDS", default=0.25, cast=float)

# IR-545 (ADR-041): every paid provider attempt is admitted against shared
# limits held in Postgres, or refused. `off` admits nothing and checks
# nothing (today's behaviour); `enforce` checks every attempt.
#
# FAIL CLOSED: none of the limits below has a default. Under `enforce`, an
# unset limit refuses paid work rather than guessing a number. No value has
# been approved (fixed-workflow pilot README §6); the ones in .env.example are
# the proposed campaign's, for illustration only.
AI_PROVIDER_ADMISSION = config("AI_PROVIDER_ADMISSION", default="off")
AI_ADMISSION_CAMPAIGN = config("AI_ADMISSION_CAMPAIGN", default="")
AI_ADMISSION_CAMPAIGN_MAX_ATTEMPTS = config("AI_ADMISSION_CAMPAIGN_MAX_ATTEMPTS", default="")
AI_ADMISSION_CAMPAIGN_MAX_INPUT_TOKENS = config("AI_ADMISSION_CAMPAIGN_MAX_INPUT_TOKENS", default="")
AI_ADMISSION_CAMPAIGN_MAX_OUTPUT_TOKENS = config("AI_ADMISSION_CAMPAIGN_MAX_OUTPUT_TOKENS", default="")
AI_ADMISSION_CAMPAIGN_MAX_COST_USD = config("AI_ADMISSION_CAMPAIGN_MAX_COST_USD", default="")
AI_ADMISSION_CAMPAIGN_MAX_ACTIVE_MINUTES = config("AI_ADMISSION_CAMPAIGN_MAX_ACTIVE_MINUTES", default="")
# The protected share of every campaign limit, kept back until the budget
# owner releases it by setting AI_ADMISSION_RESERVE_RELEASED.
AI_ADMISSION_RESERVE_FRACTION = config("AI_ADMISSION_RESERVE_FRACTION", default="")
AI_ADMISSION_RESERVE_RELEASED = config("AI_ADMISSION_RESERVE_RELEASED", default=False, cast=bool)
AI_ADMISSION_RUN_MAX_ATTEMPTS = config("AI_ADMISSION_RUN_MAX_ATTEMPTS", default="")
AI_ADMISSION_RUN_MAX_INPUT_TOKENS = config("AI_ADMISSION_RUN_MAX_INPUT_TOKENS", default="")
AI_ADMISSION_RUN_MAX_OUTPUT_TOKENS = config("AI_ADMISSION_RUN_MAX_OUTPUT_TOKENS", default="")
AI_ADMISSION_RUN_MAX_COST_USD = config("AI_ADMISSION_RUN_MAX_COST_USD", default="")
# JSON object: lane -> attempts in flight at once, e.g. {"chat": 8, "research": 3}.
# A lane it does not name is refused.
AI_ADMISSION_LANE_CONCURRENCY = config("AI_ADMISSION_LANE_CONCURRENCY", default="")
# Attempts in flight at once on any one vendor account, whatever the lane.
AI_ADMISSION_ACCOUNT_CONCURRENCY = config("AI_ADMISSION_ACCOUNT_CONCURRENCY", default="")
# JSON object: model -> {"input": US$ per million tokens, "output": ...}, plus an optional
# "long_prompt": {"from_tokens": n, "input": ..., "output": ...} (IR-1447).
# A model it does not price is refused.
AI_ADMISSION_PRICES = config("AI_ADMISSION_PRICES", default="")
# The completion cap sent with every chat-model attempt, and reserved for it.
AI_ADMISSION_MAX_OUTPUT_TOKENS = config("AI_ADMISSION_MAX_OUTPUT_TOKENS", default="")
# Queued questions waiting or running at once, and per asker.
AI_ADMISSION_QUEUE_DEPTH = config("AI_ADMISSION_QUEUE_DEPTH", default="")
AI_ADMISSION_QUEUE_PER_USER = config("AI_ADMISSION_QUEUE_PER_USER", default="")
# IR-983 (ADR-041): what an off-campus read costs, Unstructured's flat US$ per
# page. A read reserves pages x price and settles to the pages reported.
# Required for extraction only; no default.
AI_ADMISSION_EXTRACTION_UNSTRUCTURED_USD_PER_PAGE = config(
    "AI_ADMISSION_EXTRACTION_UNSTRUCTURED_USD_PER_PAGE", default=""
)
# Added to an attempt's own timeout to make its lease. Not a spending limit.
AI_ADMISSION_LEASE_GRACE_SECONDS = config("AI_ADMISSION_LEASE_GRACE_SECONDS", default=15.0, cast=float)
# IR-717 (ADR-049 §6-7): Django-signed research grants, verified inside
# PostgreSQL. Off by default; when on, every key below is required and
# Django refuses to start without it. KEYS is kid:base64url-secret pairs
# (32+ bytes each); ACTIVE_KEY signs, the others only verify while retiring.
AI_RESEARCH_GRANTS = config("AI_RESEARCH_GRANTS", default=False, cast=bool)
AI_RESEARCH_GRANT_KEYS = config("AI_RESEARCH_GRANT_KEYS", default="")
AI_RESEARCH_GRANT_ACTIVE_KEY = config("AI_RESEARCH_GRANT_ACTIVE_KEY", default="")
AI_RESEARCH_GRANT_AUDIENCE = config("AI_RESEARCH_GRANT_AUDIENCE", default="")
AI_RESEARCH_GRANT_DEPLOYMENT = config("AI_RESEARCH_GRANT_DEPLOYMENT", default="")
AI_RESEARCH_GRANT_TTL_SECONDS = config("AI_RESEARCH_GRANT_TTL_SECONDS", default=300, cast=int)
# Who decides research reads (IR-718): `application` (visible_to) or
# `database` (row policy over a restricted login). Off until cutover.
AI_RESEARCH_READ_POLICY = config("AI_RESEARCH_READ_POLICY", default="application")
AI_RESEARCH_DB_USER = config("AI_RESEARCH_DB_USER", default="")
AI_RESEARCH_DB_PASSWORD = config("AI_RESEARCH_DB_PASSWORD", default="")
# The restricted research login, as its own alias (like `admission`).
if AI_RESEARCH_READ_POLICY == "database":
    DATABASES["research"] = {
        **DATABASES["default"],
        "USER": AI_RESEARCH_DB_USER,
        "PASSWORD": AI_RESEARCH_DB_PASSWORD,
        "OPTIONS": {
            **DATABASES["default"].get("OPTIONS", {}),
            "connect_timeout": 5,
            "application_name": "iris-research-read",
        },
    }

LLM_SUMMARY_VENDOR   = config("LLM_SUMMARY_VENDOR", default="")
LLM_SUMMARY_BASE_URL = config("LLM_SUMMARY_BASE_URL", default="")
LLM_SUMMARY_API_KEY  = config("LLM_SUMMARY_API_KEY", default="")
LLM_SUMMARY_MODEL    = config("LLM_SUMMARY_MODEL", default="")
LLM_SUMMARY_FALLBACK_MODELS = config("LLM_SUMMARY_FALLBACK_MODELS", default="")
LLM_SUMMARY_REASONING = config("LLM_SUMMARY_REASONING", default=False, cast=bool)
LLM_SUMMARY_PROVIDER_ONLY = config("LLM_SUMMARY_PROVIDER_ONLY", default="")
LLM_SUMMARY_PROVIDER_PINS = config("LLM_SUMMARY_PROVIDER_PINS", default="")

# Declared but unused: describe_figure's implementation is its own spec, and
# reserving the keys here keeps the task set closed rather than growing later.
LLM_DESCRIBE_FIGURE_VENDOR   = config("LLM_DESCRIBE_FIGURE_VENDOR", default="")
LLM_DESCRIBE_FIGURE_BASE_URL = config("LLM_DESCRIBE_FIGURE_BASE_URL", default="")
LLM_DESCRIBE_FIGURE_API_KEY  = config("LLM_DESCRIBE_FIGURE_API_KEY", default="")
LLM_DESCRIBE_FIGURE_MODEL    = config("LLM_DESCRIBE_FIGURE_MODEL", default="")
LLM_DESCRIBE_FIGURE_FALLBACK_MODELS = config(
    "LLM_DESCRIBE_FIGURE_FALLBACK_MODELS", default=""
)
LLM_DESCRIBE_FIGURE_REASONING = config(
    "LLM_DESCRIBE_FIGURE_REASONING", default=False, cast=bool
)
LLM_DESCRIBE_FIGURE_PROVIDER_ONLY = config("LLM_DESCRIBE_FIGURE_PROVIDER_ONLY", default="")
LLM_DESCRIBE_FIGURE_PROVIDER_PINS = config("LLM_DESCRIBE_FIGURE_PROVIDER_PINS", default="")

# transcribe_formula (IR-1102, ADR-067 §Amendment): off until a model is set.
# A vision model; requests deny training, and retention is accepted.
LLM_TRANSCRIBE_FORMULA_VENDOR   = config("LLM_TRANSCRIBE_FORMULA_VENDOR", default="")
LLM_TRANSCRIBE_FORMULA_BASE_URL = config("LLM_TRANSCRIBE_FORMULA_BASE_URL", default="")
LLM_TRANSCRIBE_FORMULA_API_KEY  = config("LLM_TRANSCRIBE_FORMULA_API_KEY", default="")
LLM_TRANSCRIBE_FORMULA_MODEL    = config("LLM_TRANSCRIBE_FORMULA_MODEL", default="")
LLM_TRANSCRIBE_FORMULA_FALLBACK_MODELS = config(
    "LLM_TRANSCRIBE_FORMULA_FALLBACK_MODELS", default=""
)
LLM_TRANSCRIBE_FORMULA_REASONING = config(
    "LLM_TRANSCRIBE_FORMULA_REASONING", default=False, cast=bool
)
LLM_TRANSCRIBE_FORMULA_PROVIDER_ONLY = config("LLM_TRANSCRIBE_FORMULA_PROVIDER_ONLY", default="")
LLM_TRANSCRIBE_FORMULA_PROVIDER_PINS = config("LLM_TRANSCRIBE_FORMULA_PROVIDER_PINS", default="")

# UniLink's model tasks (IR-1455). Off until a model is set; all required once
# AI_UNILINK_ENABLED is on.
LLM_UNILINK_READ_VENDOR = config("LLM_UNILINK_READ_VENDOR", default="")
LLM_UNILINK_READ_BASE_URL = config("LLM_UNILINK_READ_BASE_URL", default="")
LLM_UNILINK_READ_API_KEY = config("LLM_UNILINK_READ_API_KEY", default="")
LLM_UNILINK_READ_MODEL = config("LLM_UNILINK_READ_MODEL", default="")
LLM_UNILINK_READ_FALLBACK_MODELS = config("LLM_UNILINK_READ_FALLBACK_MODELS", default="")
LLM_UNILINK_READ_PROVIDER_ONLY = config("LLM_UNILINK_READ_PROVIDER_ONLY", default="")
LLM_UNILINK_READ_PROVIDER_PINS = config("LLM_UNILINK_READ_PROVIDER_PINS", default="")
LLM_UNILINK_READ_MAX_OUTPUT_TOKENS = config("LLM_UNILINK_READ_MAX_OUTPUT_TOKENS", default="")
LLM_UNILINK_GAPS_VENDOR = config("LLM_UNILINK_GAPS_VENDOR", default="")
LLM_UNILINK_GAPS_BASE_URL = config("LLM_UNILINK_GAPS_BASE_URL", default="")
LLM_UNILINK_GAPS_API_KEY = config("LLM_UNILINK_GAPS_API_KEY", default="")
LLM_UNILINK_GAPS_MODEL = config("LLM_UNILINK_GAPS_MODEL", default="")
LLM_UNILINK_GAPS_FALLBACK_MODELS = config("LLM_UNILINK_GAPS_FALLBACK_MODELS", default="")
LLM_UNILINK_GAPS_PROVIDER_ONLY = config("LLM_UNILINK_GAPS_PROVIDER_ONLY", default="")
LLM_UNILINK_GAPS_PROVIDER_PINS = config("LLM_UNILINK_GAPS_PROVIDER_PINS", default="")
LLM_UNILINK_GAPS_MAX_OUTPUT_TOKENS = config("LLM_UNILINK_GAPS_MAX_OUTPUT_TOKENS", default="")
LLM_UNILINK_JUDGE_VENDOR = config("LLM_UNILINK_JUDGE_VENDOR", default="")
LLM_UNILINK_JUDGE_BASE_URL = config("LLM_UNILINK_JUDGE_BASE_URL", default="")
LLM_UNILINK_JUDGE_API_KEY = config("LLM_UNILINK_JUDGE_API_KEY", default="")
LLM_UNILINK_JUDGE_MODEL = config("LLM_UNILINK_JUDGE_MODEL", default="")
LLM_UNILINK_JUDGE_FALLBACK_MODELS = config("LLM_UNILINK_JUDGE_FALLBACK_MODELS", default="")
LLM_UNILINK_JUDGE_PROVIDER_ONLY = config("LLM_UNILINK_JUDGE_PROVIDER_ONLY", default="")
LLM_UNILINK_JUDGE_PROVIDER_PINS = config("LLM_UNILINK_JUDGE_PROVIDER_PINS", default="")
LLM_UNILINK_JUDGE_MAX_OUTPUT_TOKENS = config("LLM_UNILINK_JUDGE_MAX_OUTPUT_TOKENS", default="")

# ---- The verbatim history window (IR-449, ADR-026 §6) -------------------
#
# How much of a Conversation goes into the prompt verbatim. This was
# `MAX_HISTORY_TURNS = 6` -- a count of Turns, which is a proxy for the
# thing that matters. Six one-line exchanges spent a fraction of the room
# they could have used, and six long answers (the separate-universe answer
# in IR-443 is ~350 words by itself) produced a prompt several times larger
# than intended, in the resolver call and the answering call both, with no
# ceiling anywhere. The window now fills newest-first until this budget is
# reached and then stops; the newest Turn is always included, truncated
# rather than dropped, because a follow-up with nothing before it in view is
# the IR-445 failure again.
#
# Read per request by apps.ai.history.history_token_budget(), and mirrored
# by apps.ai.history.DEFAULT_HISTORY_TOKEN_BUDGET, which a test holds to
# this value.
#
# WHY 3000. It is set to hold roughly what the old six Turns held for a
# conversation of ordinary length -- a question plus a few-hundred-token
# answer, six times over -- so this change moves the *shape* of the bound
# and not, by implication, the amount of history a typical conversation
# gets. Short exchanges now reach further back and long ones reach less far,
# which is the point; the middle case is deliberately left where it was.
#
# THE COMBINED CEILING, stated here so IR-397 reconciles against a number.
# This budget covers the verbatim window only. The answering prompt also
# holds memory's recalled Turns (AI_MEMORY_RECALL_MAX_DISTANCE bounds their
# relevance, `MAX_RECALLED_TURNS = 4` their count, and nothing bounds their
# tokens) and the `Sources:` block, whose budget is IR-397's to add. The
# ceiling the two halves are meant to add up to is **12000 estimated
# tokens**: 3000 here, ~2000 for four recalled Turns at the same scale, and
# ~7000 for the sources half, leaving room for the question and the system
# prompt. IR-449 shipped first and capped its half; IR-397 ships second and
# owns reconciling the sources half against that total, and bounding the
# recall half if it chooses to.
AI_HISTORY_TOKEN_BUDGET = config("AI_HISTORY_TOKEN_BUDGET", default=3000, cast=int)

# Safety margin on every count made against the budget above. Mirrored by
# apps.ai.history.DEFAULT_TOKEN_MARGIN.
#
# WHY A MARGIN EXISTS. Counting is local and uses the tokenizer this
# repository already pins -- the SHA-256-pinned Qwen2 BPE vocabulary at
# apps/ai/chunking/tokenizer/voyage-context-4.json, through the pinned
# `tokenizers` runtime. No new dependency, nothing downloaded at build or
# run time, and real BPE tokens rather than words. But that vocabulary is
# `voyage-context-4`'s, while the model being budgeted for is a Llama- or
# Qwen-class model on Groq or one of OpenRouter's many, so the count is an
# estimate of the answering model's tokens and not a measurement of them.
# A budget needs a number that is stable, conservative and monotonic, not
# one that is exact, so every count is multiplied by this and rounded up.
#
# WHY NOT A VOCABULARY PER MODEL. ADR-036 sanctions two vendors and
# OpenRouter alone fronts hundreds of models; shipping a tokenizer per
# answering model is unbounded maintenance for a number that only has to be
# roughly right. And there is no vendor endpoint that would do it instead:
# OpenRouter reports prompt_tokens in the response `usage` field and serves
# historical figures at GET /api/v1/generation?id=, Groq is the same shape,
# and both require the request to have already been made.
#
# WHY 1.15. English prose tokenizes within roughly a tenth either way across
# the modern 100k-150k-vocabulary BPEs, Qwen2's and Llama-3's among them, so
# 15% covers that spread in the conservative direction and leaves a little
# over. It is a defensible guess and not a measurement, which is the honest
# description: IR-330 "Capture LLM token usage per Turn" (Deferred Until
# Validation) would record the real `usage` figures this estimate could be
# calibrated against, and that is the ticket that turns this number into
# one. Values below 1.0 are clamped to 1.0 -- a margin that made the
# estimate smaller than the count would defeat its own purpose.
AI_HISTORY_TOKEN_MARGIN = config("AI_HISTORY_TOKEN_MARGIN", default=1.15, cast=float)

# ---- Hybrid retrieval (IR-395, ADR-033 §1-2) ----------------------------
#
# Two halves of one technique, in two settings because ADR-033 §1 (merge the
# keyword and vector lists by rank) and §2 (the keyword index participates in
# retrieval at all) are two decisions. Neither does anything alone, and
# `apps/ai/evaluation/techniques.py` says so: fusion is one technique in two
# settings, so a run moves both together.
#
# **Both default off**, so an upgrade changes nothing: retrieval stays
# vector-only on the healthy path and full-text search keeps only its ADR-008
# outage job. ADR-033 §5 moves a default only once a run of the ADR-023
# harness shows the change helps, and that run is IR-402's -- not this
# ticket's, whatever its own numbers say.
AI_KEYWORD_RETRIEVAL_ENABLED = config(
    "AI_KEYWORD_RETRIEVAL_ENABLED", default=False, cast=bool
)
AI_RETRIEVAL_FUSION_ENABLED = config(
    "AI_RETRIEVAL_FUSION_ENABLED", default=False, cast=bool
)

# ---- Section-aligned embedding windows (IR-1056) ----------------------
# Off until a trial run shows it helps; re-embed with `backfill_embeddings --force` after.
AI_SECTION_ALIGNED_WINDOWS = config("AI_SECTION_ALIGNED_WINDOWS", default=False, cast=bool)

# ---- Formulas in the indexed text (IR-1102, ADR-067 §Amendment) ----------
# Readers always see a transcribed formula's LaTeX. On, it and its description
# also enter the chunk's embedded and keyword-indexed text. Read at chunking,
# so moving it needs a re-chunk. On by owner decision (IR-1149, ADR-067 amendment 2026-11-15).
AI_FORMULA_TEXT_INDEXED = config("AI_FORMULA_TEXT_INDEXED", default=True, cast=bool)

# Figures as passages of their own in the structural strategy (IR-1054): each
# captioned or described Figure leaves the text flow and is citable alone.
# Read at chunking, so moving it needs a re-chunk. On since measured
# (docs/evaluation/runs/2026-11-15-ir1054-hybrid/, ADR-067 IR-1054 amendment).
AI_CHUNK_FIGURE_PASSAGES = config("AI_CHUNK_FIGURE_PASSAGES", default=True, cast=bool)

# Structural passages under this many tokens merge with a neighbouring section
# under the same parent heading (IR-1147). 0 is off. Re-chunk after moving it.
# 450 since measured (ADR-067 IR-1147 amendment).
AI_CHUNK_SIBLING_MERGE_FLOOR = config("AI_CHUNK_SIBLING_MERGE_FLOOR", default=450, cast=int)

# ---- What the reranker reads (IR-1125, ADR-033 §5) --------------------
# Modes in apps/ai/retrieval/reranker_input.py. fallback since IR-1125 (ADR-033).
AI_RERANKER_READS = config("AI_RERANKER_READS", default="fallback")
if AI_RERANKER_READS not in ("today", "embedded", "described", "fallback"):
    raise ImproperlyConfigured(
        "AI_RERANKER_READS must be today, embedded, described or fallback, "
        f"not {AI_RERANKER_READS!r}"
    )

# ---- Vector scan depth (IR-440) ---------------------------------------
# pgvector's HNSW default (40) capped filtered queries at 40 rows. 1..1000.
AI_HNSW_EF_SEARCH = config("AI_HNSW_EF_SEARCH", default=200, cast=int)

# ---- Conversational controller limits (IR-593, spec §7) -------------------
# No defaults: unset, the controller refuses (fail closed). Tests use
# `apps.ai.controller.budget.FAKE_TEST_PROFILE`, never production numbers.
def _optional(cast):
    return lambda value: None if value in ("", None) else cast(value)

# ---- Voyage (ADR-015, IR-128) -------------------------------------------
#
# One vendor for both stages, embedding and reranking, with no alternative in
# scope. `voyage-context-4` is a *contextualized* chunk embedder: it sees a
# chunk's neighbours, which is why ADR-015 notes it may reduce the need for
# the context-path prefix on the embedded string specifically.
#
# The key has no default and no local fallback -- ADR-008 rejected a local
# model and ADR-015's short-lived local lane was removed the same day for
# contradicting it. `VoyageEmbeddingProvider` therefore raises when the key is
# absent rather than degrading silently.
#
# Deliberately *not* wired into `required()` or `production_problems()`: the
# query lane that consumes Voyage is not built yet (IR-129 onward), and a
# start-up check would break every deployment and CI job that does not use
# RAG. The start-up assertion belongs with the switch that turns the query
# lane on, not with the adapter.
VOYAGE_API_KEY         = config("VOYAGE_API_KEY", default="")
VOYAGE_EMBED_MODEL     = config("VOYAGE_EMBED_MODEL", default="voyage-context-4")
# VOYAGE_EMBED_DIMENSIONS was removed by IR-280. The dimension Voyage is asked
# to emit and the width of the column that stores it are one number, and two
# settings for one number is the drift this ticket closed everywhere else:
# `VOYAGE_EMBED_DIMENSIONS=512` would have produced 512-vectors for a 1024
# column. The adapter now takes it from `apps.ai.models.VECTOR_COLUMN_DIMENSIONS`,
# which a migration ties to the active `EmbeddingSpace` row.
VOYAGE_RERANK_MODEL    = config("VOYAGE_RERANK_MODEL", default="rerank-3")
VOYAGE_TIMEOUT_SECONDS = config("VOYAGE_TIMEOUT_SECONDS", default=60, cast=int)

# The institution and Area terms the `institution_term` rule raises on.
# Deployment-specific under ADR-005's instance-per-tenant posture, while the
# other four rules' generic English terms are in code. Read only by the
# offline detector (`manage.py eval_evidence`) since IR-957 retired the shadow.
AI_EVIDENCE_INSTITUTION_TERMS = config(
    "AI_EVIDENCE_INSTITUTION_TERMS",
    default=(
        "CIT-U,CIT University,Cebu Institute of Technology,IRIS,"
        "this repository,the repository"
    ),
    cast=lambda v: tuple(s.strip() for s in str(v).split(",") if s.strip()),
)
AI_EVIDENCE_AREA_TERMS = config(
    "AI_EVIDENCE_AREA_TERMS",
    default="",
    cast=lambda v: tuple(s.strip() for s in str(v).split(",") if s.strip()),
)

# ---- Embedding spend (IR-282) -------------------------------------------
#
# Indexing is metered per token, and `AI_CHUNK_MAX_TOKENS` counts whitespace
# words rather than tokenizer tokens — about 44% under the real BPE count
# (IR-243, deliberately not recalibrated ahead of IR-133's evidence). A
# misconfigured ceiling therefore turns one corpus run into a large bill
# quietly, which is the failure this pair of settings exists to bound.
#
# The ceiling is a refusal, not a warning: `backfill_embeddings` prints its
# estimate and stops when the estimate exceeds this, and raising it is a
# deliberate act by whoever is paying. 0 disables the guard.
AI_EMBEDDING_TOKEN_CEILING = config(
    "AI_EMBEDDING_TOKEN_CEILING", default=2_000_000, cast=int
)
# A paper whose active chunks sum past this gets no AI Overview (IR-432): the
# state is `unavailable` with reason `too_large`, nothing is stored and no model
# is called. Default ~7x the 14,600-token mean of the proxy corpus, which clears
# papers past voyage-context-4's 32k window (IR-423). 0 disables.
AI_OVERVIEW_TOKEN_CEILING = config(
    "AI_OVERVIEW_TOKEN_CEILING", default=100_000, cast=int
)
# A `generating` overview claim older than this is re-queued on the next read
# (IR-650): its task was lost. Longer than the task's retries. 0 disables.
AI_OVERVIEW_CLAIM_TIMEOUT_SECONDS = config(
    "AI_OVERVIEW_CLAIM_TIMEOUT_SECONDS", default=900, cast=int
)
# Full-paper briefs remain off pending acceptance of their proposed ADR.
# Generation additionally requires enforced shared provider admission.
AI_PAPER_BRIEFS_ENABLED = config("AI_PAPER_BRIEFS_ENABLED", default=False, cast=bool)
# UniLink (IR-1452). Off, every UniLink route answers 404. Leave it off until
# ADR-081 and ADR-082 are Accepted.
AI_UNILINK_ENABLED = config("AI_UNILINK_ENABLED", default=False, cast=bool)
# Approximate, and printed as approximate. Vendor pricing is not in this
# repository's control, so this is a figure for deciding whether a run is
# worth starting, never a quote. Voyage's contextualized-embedding list price
# at the time of writing; check it before trusting a large number.
#
# Corrected 2026-09-20: was 0.18, verified against Voyage's published pricing
# page during a live cost-verification session -- voyage-context-4 lists at
# 0.12/M tokens, not 0.18. The stale figure had been overstating every dry-run
# estimate by 50%, in the direction of caution rather than the dangerous one,
# but a pre-flight number that is wrong on the safe side is still wrong.
AI_EMBEDDING_COST_PER_MILLION_TOKENS = config(
    "AI_EMBEDDING_COST_PER_MILLION_TOKENS", default=0.12, cast=float
)

# AI_EMBEDDING_MODEL and AI_EMBEDDING_DIMENSIONS were removed by IR-280. They
# named a second embedding model and dimension alongside the VOYAGE_EMBED_*
# family above, and the three declarations disagreed: 1536 here, 1024 there,
# and `all-MiniLM-L6-v2` in .env.example. `voyage-context-4` emits 2048, 1024,
# 512 or 256 and never 1536, so the vector columns those settings sized could
# not have held a real vector. What produced a vector is now the active
# `EmbeddingSpace` row (ADR-015); what the columns are wide enough for is
# `apps.ai.models.VECTOR_COLUMN_DIMENSIONS`, which a migration and a test tie
# to that row.
# OPENAI_API_KEY was removed by IR-319: nothing under backend/ read it. The
# `openai` package stays (see requirements/base.txt) as the SDK for every
# OpenAI-compatible vendor, keyed by LLM_API_KEY below, not this setting.
# ANTHROPIC_API_KEY and AI_LLM_MODEL were removed by ADR-036. Anthropic is not
# used, and a setting nothing reads is the defect this codebase keeps finding
# (REDIS_URL in IR-132, EXTRACTION_TIMEOUT in the compose comments). The
# inference provider is configured by LLM_BASE_URL / LLM_API_KEY / LLM_MODEL
# above.
# Which Extractor reads manuscripts (IR-838); read only in apps.ai.extraction.
# Unstructured is the only value (IR-988, ADR-067).
EXTRACTION_BACKEND = config("EXTRACTION_BACKEND", default="unstructured")
# Unstructured's Platform API, hi_res (IR-985, ADR-067); read only in
# apps.ai.extraction. With DEBUG off Django refuses to start without a key;
# with DEBUG on it starts, and reads fail as unavailable until one is set.
UNSTRUCTURED_PLATFORM_API_KEY = config("UNSTRUCTURED_PLATFORM_API_KEY", default="")
UNSTRUCTURED_BASE_URL = config("UNSTRUCTURED_BASE_URL", default="https://api.unstructuredapp.io")
# One attempt's timeout is base + per page x its page count; a timeout retries once.
UNSTRUCTURED_TIMEOUT_BASE_SECONDS = config("UNSTRUCTURED_TIMEOUT_BASE_SECONDS", default=120, cast=int)
UNSTRUCTURED_TIMEOUT_PER_PAGE_SECONDS = config("UNSTRUCTURED_TIMEOUT_PER_PAGE_SECONDS", default=10, cast=int)
# Sizes the declared timeout when PDF_VALIDATION_MAX_PAGES is unset.
UNSTRUCTURED_MAX_PAGES = config("UNSTRUCTURED_MAX_PAGES", default=1000, cast=int)
# Figures kept per read, and pixels per Figure image (IR-987).
UNSTRUCTURED_MAX_FIGURES = config("UNSTRUCTURED_MAX_FIGURES", default=200, cast=int)
UNSTRUCTURED_MAX_FIGURE_PIXELS = config("UNSTRUCTURED_MAX_FIGURE_PIXELS", default=16_000_000, cast=int)
# Nothing in Django reads this any more (IR-281). ADR-024 took the indexing
# path off the gateway — it posted to a route the gateway never registered, at
# an endpoint returning no vector field — and Django now embeds in-process
# through the `EmbeddingProvider` port. The setting stays because ADR-014
# keeps the service for its streaming-chat mandate, which is still gated on
# that ADR's preconditions plus ADR-017's ASGI deployment.
AI_GATEWAY_URL         = config("AI_GATEWAY_URL", default="http://ai-gateway:8001") # AI Gateway endpoint
# Proves a caller is the AI runtime (IR-1440): its own SERVICE_SECRET, checked before
# Django serves it a Figure. Unset refuses every such call.
AI_GATEWAY_SERVICE_SECRET = config("AI_GATEWAY_SERVICE_SECRET", default="")

# ---- Chunking (ADR-013) --------------------------------------------------
#
# The knobs the ingestion pipeline builds its ChunkingOptions from. They are
# configuration rather than constants because IR-116's exit criterion is a
# person reading fifty real chunks and choosing the ceiling from what they
# see — so changing it must be a deployment decision, not a code change.
#
# Blank means the domain's own DEFAULT_STRATEGY, resolved in
# apps.ai.ingestion.pipeline. Naming it here would put a third copy of the
# strategy id in the tree -- and this is the copy that could silently drift
# from the registry, because a settings module must not import an app
# package to check itself against it.
AI_CHUNK_STRATEGY      = config("AI_CHUNK_STRATEGY", default="")
# Real voyage-context-4 tokens (IR-287).
# ADR-067 decision 14: packing aims for the target (IR-1054 sweeps it); no
# chunk, trail included, passes the ceiling.
# Blank means 700, or the ceiling if that is smaller.
AI_CHUNK_TARGET_TOKENS = config(
    "AI_CHUNK_TARGET_TOKENS", default="", cast=lambda v: int(v) if str(v).strip() else None
)
AI_CHUNK_MAX_TOKENS    = config("AI_CHUNK_MAX_TOKENS", default=2000, cast=int)
# Blank means "derive from the target" — see ChunkingOptions.effective_min_tokens,
# which explains why a fixed default would be a footgun.
AI_CHUNK_MIN_TOKENS    = config(
    "AI_CHUNK_MIN_TOKENS", default="", cast=lambda v: int(v) if str(v).strip() else None
)
# 64 real tokens, the equivalent of the 48 words this was before IR-287.
AI_CHUNK_CONTEXT_PATH_MAX_TOKENS = config(
    "AI_CHUNK_CONTEXT_PATH_MAX_TOKENS", default=64, cast=int
)
# A bibliography is 10-20% of a thesis by tokens and retrieves uniformly
# badly, so it is excluded here and kept in extracted_text for full-text
# search.
#
# The navigation indexes join it as of IR-246. IR-116's run on two real CIT-U
# submissions answered the open question this comment used to pose: the extractor
# does emit a real `Table of Contents` heading, so these are detectable by
# name. They earn exclusion on the same grounds as a bibliography and then
# some -- a table of contents holds every section name in the document and
# none of their content, so it scores against a query about any section and
# returns a page number. On record 30 it ranked within 0.005 of the correct
# answer for "user characteristics and constraints".
#
# The title block is deliberately still chunked: institution, title and
# authors are the document's identity, which is the one part of front matter
# worth retrieving. Acknowledgements are still undecided -- neither test
# submission had one, and guessing is what this list is trying to stop.
AI_CHUNK_EXCLUDE_SECTIONS = config(
    "AI_CHUNK_EXCLUDE_SECTIONS",
    default=(
        "References,Bibliography,Works Cited,Literature Cited,"
        "Table of Contents,Contents,List of Tables,List of Figures"
    ),
    cast=lambda v: tuple(s.strip() for s in str(v).split(",") if s.strip()),
)

# ---- Account recovery (ADR-045 §8, IR-642) --------------------------------
#
# The accepted defaults. Changing one is a security review and an updated test,
# not a tuning knob. Every limit must be a positive whole number and both
# secrets must be set, or Django refuses to start: a missing limit or key must
# never quietly switch a protection off. Links are built on FRONTEND_URL only,
# never on the request's Host.
RECOVERY_RESET_TTL_SECONDS        = config("RECOVERY_RESET_TTL_SECONDS", default=1800, cast=int)
RECOVERY_VERIFICATION_TTL_SECONDS = config("RECOVERY_VERIFICATION_TTL_SECONDS", default=86400, cast=int)
RECOVERY_COOLDOWN_SECONDS         = config("RECOVERY_COOLDOWN_SECONDS", default=60, cast=int)
RECOVERY_REQUEST_IP_10M           = config("RECOVERY_REQUEST_IP_10M", default=10, cast=int)
RECOVERY_REQUEST_IP_DAY           = config("RECOVERY_REQUEST_IP_DAY", default=50, cast=int)
RECOVERY_CONFIRM_IP_10M           = config("RECOVERY_CONFIRM_IP_10M", default=30, cast=int)
RECOVERY_RECIPIENT_HOUR           = config("RECOVERY_RECIPIENT_HOUR", default=5, cast=int)
RECOVERY_RECIPIENT_DAY            = config("RECOVERY_RECIPIENT_DAY", default=10, cast=int)
RECOVERY_DISPATCH_INTERVAL_SECONDS = config("RECOVERY_DISPATCH_INTERVAL_SECONDS", default=30, cast=int)
RECOVERY_INTENT_TTL_SECONDS       = config("RECOVERY_INTENT_TTL_SECONDS", default=600, cast=int)
RECOVERY_MAIL_MAX_ATTEMPTS        = config("RECOVERY_MAIL_MAX_ATTEMPTS", default=4, cast=int)
RECOVERY_RECORD_RETENTION_DAYS    = config("RECOVERY_RECORD_RETENTION_DAYS", default=7, cast=int)
#: Delays before retries 1-3 of a transient SMTP failure. Fixed by ADR-045 §6.
RECOVERY_MAIL_RETRY_DELAYS        = (30, 120, 300)

#: Keys recipient and address identifiers in the limit counters. Separate from
#: SECRET_KEY, so rotating one does not silently reset or expose the other.
RECOVERY_COUNTER_HMAC_KEY = config("RECOVERY_COUNTER_HMAC_KEY", default="")
#: Fernet keys, comma-separated. The first encrypts; every one decrypts, so a
#: rotation keeps the old key listed until its pending intents have expired.
RECOVERY_MAIL_ENCRYPTION_KEY = config("RECOVERY_MAIL_ENCRYPTION_KEY", default="", cast=csv_list)
#: Addresses of the reverse proxy whose X-Forwarded-For is believed. Empty
#: means none: the limits then count the connecting address, which a client
#: cannot forge, rather than a header it can.
RECOVERY_TRUSTED_PROXIES = config("RECOVERY_TRUSTED_PROXIES", default="", cast=csv_list)

_recovery_problems = recovery_problems(
    limits={
        name: globals()[name]
        for name in (
            "RECOVERY_RESET_TTL_SECONDS", "RECOVERY_VERIFICATION_TTL_SECONDS",
            "RECOVERY_COOLDOWN_SECONDS", "RECOVERY_REQUEST_IP_10M",
            "RECOVERY_REQUEST_IP_DAY", "RECOVERY_CONFIRM_IP_10M",
            "RECOVERY_RECIPIENT_HOUR", "RECOVERY_RECIPIENT_DAY",
            "RECOVERY_DISPATCH_INTERVAL_SECONDS", "RECOVERY_INTENT_TTL_SECONDS",
            "RECOVERY_MAIL_MAX_ATTEMPTS", "RECOVERY_RECORD_RETENTION_DAYS",
        )
    },
    counter_hmac_key=RECOVERY_COUNTER_HMAC_KEY,
    mail_encryption_keys=RECOVERY_MAIL_ENCRYPTION_KEY,
    secret_key=SECRET_KEY,
    retry_delays=RECOVERY_MAIL_RETRY_DELAYS,
)
if _recovery_problems:
    raise ImproperlyConfigured(
        "Account recovery is not configured (ADR-045 §8):\n  - "
        + "\n  - ".join(_recovery_problems)
    )
del _recovery_problems
CELERY_BEAT_SCHEDULE["recovery-dispatch"]["schedule"] = float(RECOVERY_DISPATCH_INTERVAL_SECONDS)

# ---- Registration -----------------------------------------------------------

def email_domains(value):
    """Domains as registration compares them: lower case, no leading "@" (IR-660)."""
    return [domain.strip().lower().lstrip("@") for domain in csv_list(value)]

# The email domains registration accepts, comma-separated, e.g. "cit.edu" (IR-660).
# Matching is exact and ignores case, so "cit.edu.evil.com" and "evilcit.edu" are
# refused. Development may leave it empty to accept any domain; production
# requires it (settings/production.py). Existing accounts are never re-checked.
REGISTRATION_EMAIL_DOMAINS = config("REGISTRATION_EMAIL_DOMAINS", default="", cast=email_domains)

# Days an unverified registration lasts before the daily job removes it (ADR-051
# decision 24, IR-705). A setting, not one of the System Admin's retention
# periods. Below 1 would remove every unverified registration, so Django refuses.
UNVERIFIED_REGISTRATION_DAYS = config("UNVERIFIED_REGISTRATION_DAYS", default=30, cast=int)
if _problem := positive_whole_number("UNVERIFIED_REGISTRATION_DAYS", UNVERIFIED_REGISTRATION_DAYS):
    raise ImproperlyConfigured(_problem)
del _problem

# ---- Axes (brute force protection) --------------------------------------

# Off for now (IR-865): the lockout got in the way of development. AXES_ENABLED=True
# turns it back on with no code change, and it must be on before launch. Until then
# only the per-address sign-in throttle (API_THROTTLE_LOGIN) limits guessing.
AXES_ENABLED = config("AXES_ENABLED", default=False, cast=bool)
AXES_FAILURE_LIMIT = config("AXES_FAILURE_LIMIT", default=3, cast=int)
AXES_LOCKOUT_PARAMETERS = [["username", "ip_address"]]
# How many proxies sit in front of Django, nginx included. Zero trusts no
# forwarded address, which is development talking to Django directly (IR-656).
TRUSTED_PROXY_COUNT = config("TRUSTED_PROXY_COUNT", default=0, cast=int)
AXES_CLIENT_IP_CALLABLE = "apps.accounts.client_address.client_address"
# The key axes reads the username from. It defaults to the user model's
# USERNAME_FIELD (`email`), but LoginView authenticates with `username=`, so
# axes found none and recorded every failure against no user at all (IR-555).
AXES_USERNAME_FORM_FIELD = "username"
AXES_RESET_ON_SUCCESS = True
AXES_COOLOFF_TIME = timedelta(
    minutes=config("AXES_COOLOFF_TIME_MINUTES", default=10, cast=int)
)
# A JSON 429 naming the lock and when axes will admit the next attempt, so the
# sign-in screen counts down to the server's time rather than its own (IR-555).
AXES_LOCKOUT_CALLABLE = "apps.accounts.lockout.lockout_response"

# ---- Internationalisation -----------------------------------------------

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Manila"
# Celery would follow TIME_ZONE on its own. Named so the beat hours above, all
# written in Manila's time, can't move with a change to either one (IR-1019).
CELERY_TIMEZONE = TIME_ZONE
USE_I18N = True
USE_TZ = True

# TODO: configure django-storages for S3 in production
# TODO: configure Sentry in production settings
# IR-830: missing limits disable PDF intake rather than permit an unlimited parser.
PDF_VALIDATION_WALL_SECONDS = config("PDF_VALIDATION_WALL_SECONDS", default="", cast=lambda v: float(v) if v else None)
PDF_VALIDATION_MEMORY_MIB = config("PDF_VALIDATION_MEMORY_MIB", default="", cast=lambda v: int(v) if v else None)
PDF_VALIDATION_MAX_PAGES = config("PDF_VALIDATION_MAX_PAGES", default="", cast=lambda v: int(v) if v else None)
PDF_VALIDATION_MAX_OBJECTS = config("PDF_VALIDATION_MAX_OBJECTS", default="", cast=lambda v: int(v) if v else None)
PDF_VALIDATION_MAX_DEPTH = config("PDF_VALIDATION_MAX_DEPTH", default="", cast=lambda v: int(v) if v else None)
# IR-666, ADR-074: every upload is scanned by clamd before it is stored, and an
# upload is refused while the scanner is down (fail closed). With DEBUG off,
# Django won't start without MALWARE_SCAN=clamd and MALWARE_SCAN_HOST; "off" is
# for development only (development.py makes it the default there).
MALWARE_SCAN = config("MALWARE_SCAN", default="clamd")
MALWARE_SCAN_HOST = config("MALWARE_SCAN_HOST", default="")
MALWARE_SCAN_PORT = config("MALWARE_SCAN_PORT", default=3310, cast=int)
# Long enough for a 50 MB file and a signature reload, which holds scans (ADR-074 decision 5).
MALWARE_SCAN_TIMEOUT_SECONDS = config("MALWARE_SCAN_TIMEOUT_SECONDS", default=60, cast=float)
# IR-1053: the PDF evidence reader's own sandbox, beside PDF_VALIDATION_MAX_PAGES
# and the 50 MB upload cap. Required: unset, extraction stores no evidence.
PDF_EVIDENCE_WALL_SECONDS = config("PDF_EVIDENCE_WALL_SECONDS", default="", cast=lambda v: float(v) if v else None)
PDF_EVIDENCE_MEMORY_MIB = config("PDF_EVIDENCE_MEMORY_MIB", default="", cast=lambda v: int(v) if v else None)
# IR-871: the review text reader's own sandbox limits (ADR-058 §1 as amended).
# A layout read does more work than the upload check, so it doesn't borrow those.
# All unset: nothing is read and each text waits `unavailable` for
# `read_review_texts`. Partly set, or not finite and positive: startup fails.
REVIEW_TEXT_WALL_SECONDS = config("REVIEW_TEXT_WALL_SECONDS", default="", cast=lambda v: float(v) if v else None)
REVIEW_TEXT_MEMORY_MIB = config("REVIEW_TEXT_MEMORY_MIB", default="", cast=lambda v: int(v) if v else None)
REVIEW_TEXT_MAX_PAGES = config("REVIEW_TEXT_MAX_PAGES", default="", cast=lambda v: int(v) if v else None)
