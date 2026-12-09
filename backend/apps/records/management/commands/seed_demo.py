"""One seeder: accounts, the Discover catalogue, and a record in every pipeline state (IR-227).

    python manage.py seed_demo

**This replaces four separate seeders**, which between them used two account
namespaces and two passwords, and which had to be run in the right order by
hand through `manage.py shell <`:

    scripts/seed_demo_users.py       -> accounts (this file, phase 1)
    scripts/seed_demo_records.py     -> the Discover catalogue (phase 3)
    scripts/seed_demo_clearances.py  -> a record mid-clearance (phase 4)
    accounts/.../seed_test_users.py  -> a second, `iris-*` account set at a
                                        different password; deleted outright

Logins are `<role>@iris.test` at `IrisDemo123!`. They were `<role>@cit.edu`
until IR-1067, but those office addresses are CIT-U's real mailboxes, so a demo
server's notifications reached the real offices. `.test` is reserved (RFC 6761)
and never delivered; the `<role>@` part and the password are unchanged.

**Everything goes through the real adviser-first services.**
never an assignment to `pipeline_status`. That is the point rather than a
style preference, and it is what the deleted scripts got wrong:
`seed_demo_records.py` wrote `record.pipeline_status = "published"` directly,
and `seed_demo_clearances.py` hand-built `Review` and `RecordClearance` rows and
then backdated their timestamps *past the ORM* to fake a preserved clearance.
Both produced states the workflow itself never produced, so neither proved
anything about the workflow -- and a faked state drifts silently the moment the
real routing changes.

**The two records that matter are the last two.**

`[DEMO] Declined by IERC, ITSO and KTTO preserved` is awaiting resubmission:
IERC has asked for a revision, ITSO and KTTO have cleared. That is the demo you
*drive*: edit or upload, submit a new version, and watch one office reset while
two survive.

`[DEMO] Resubmitted, ITSO and KTTO preserved` has already been through it, so
the paper view's "Preserved" badges render on arrival. This is what
`seed_demo_clearances.py` was for -- except that script set `pipeline_status`
and the clearance rows by hand and never set `last_resubmitted_at`, which is
what `preserved` is actually derived from (IR-139). Here the badge is a
consequence of a real resubmission, so it cannot disagree with the rule.

Idempotent: records are keyed by title and skipped if present. Accounts are
re-saved every run, so **re-running resets the eleven passwords to the default**,
and every office account's coordinator flag to what is seeded -- say so before a
rehearsal if someone has changed one.

Refuses to run with `DEBUG` off unless `--force`, because these are
known-password accounts.
"""

from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.accounts.models import College, Course, Role, StudentProfile, User
from apps.accounts.notice import answer_notice, current_notice_number
# Every seeded account has seen every student tour (IR-1342), so a demo login
# is never walked through a page by surprise, on a database seeded after the
# migration that marks existing accounts as well as before it.
from apps.accounts.tours import TOUR_KEYS
from apps.records.ai_answer import store_on_new_draft
from apps.documents.models import RecordUpload, UploadSlot
from apps.records import lifecycle
from apps.records.embargo import mark_released, set_embargo
from apps.records.models import (
    Author,
    Classification,
    Record,
    RecordOwner,
    RecordType,
)
from core.enums import IpFiling, IpKind, Office, PipelineStatus, RecordTypeName, RoleName

#: The convention that already existed, kept deliberately (see module docstring).
PASSWORD = "IrisDemo123!"

#: email, first, last, role
ROLE_ACCOUNTS = [
    ("student@iris.test", "Sam", "Student", RoleName.STUDENT),
    ("adviser@iris.test", "Ana", "Adviser", RoleName.ADVISER),
    ("rdco@iris.test", "Rita", "Cruz", RoleName.RDCO),
    ("itso@iris.test", "Ivan", "Santos", RoleName.ITSO),
    ("ierc@iris.test", "Elena", "Reyes", RoleName.IERC),
    ("ktto@iris.test", "Karl", "Tan", RoleName.KTTO),
]

#: One coordinator per office (IR-478, ADR-032 §4), beside the plain
#: `<role>@iris.test` member above, so the demo can show that a member claims
#: from the pool and a coordinator assigns it. The plain accounts are seeded
#: with the flag off. email, first, last, role
COORDINATOR_ACCOUNTS = [
    ("itso.coordinator@iris.test", "Irene", "Villanueva", RoleName.ITSO),
    ("ierc.coordinator@iris.test", "Edgar", "Mendoza", RoleName.IERC),
    ("ktto.coordinator@iris.test", "Katrina", "Lopez", RoleName.KTTO),
    ("rdco.coordinator@iris.test", "Ramon", "Bautista", RoleName.RDCO),
]

#: The seventh account: **the System Admin, and a Django superuser too.**
#:
#: The System Admin runs IRIS itself: the Audit Log, system settings and office
#: roles (ADR-051 §3, IR-781). RDCO administers people's accounts and the request
#: queues. The superuser flag only opens Django's admin site, because IR-165 left
#: `is_superuser` with no API standing, so the role is what this account does in
#: IRIS. ADR-051 §6 lets only this demo login hold both; a real System Admin is a
#: named person's account and not a superuser.
ADMIN_EMAIL = "admin@iris.test"

CLASSIFICATIONS = [
    "Artificial Intelligence",
    "Internet of Things",
    "Clean Energy",
    "Healthcare & MedTech",
    "Cybersecurity",
    "Agriculture Technology",
]

#: The Discover catalogue. Owners are college-linked so the `college` filter --
#: which joins Record -> owners -> student_profile -> course -> department ->
#: college -- has something to match on.
#:
#: title, classification, type, year, is_ip, IP document (kind and ITSO's status, IR-1356),
#: commercial, extension, college, authors. A Filed or Approved document gives
#: the paper its public IP label; one still in application shows none.
CATALOGUE = [
    ("Retrieval-Augmented Generation for Institutional Research Discovery",
     "Artificial Intelligence", RecordTypeName.THESIS_RESEARCH, 2026, True, (IpKind.PATENT, IpFiling.FILED), True, False, "CCS",
     ["Sam Student", "Ana Adviser"]),
    ("A Low-Cost IoT Flood Sensor Network for Cebu Barangays",
     "Internet of Things", RecordTypeName.PROJECT, 2025, True, (IpKind.UTILITY_MODEL, IpFiling.APPROVED), True, True, "CEA",
     ["Miguel Torres", "Rita Cruz"]),
    ("Solar-Assisted Water Purification for Off-Grid Island Communities",
     "Clean Energy", RecordTypeName.THESIS_RESEARCH, 2025, False, None, False, True, "CEA",
     ["Liza Fernandez"]),
    ("Machine Learning Triage Support for Rural Health Units",
     "Healthcare & MedTech", RecordTypeName.THESIS_RESEARCH, 2024, True, (IpKind.COPYRIGHT, IpFiling.FILED), False, False, "CNAHS",
     ["Joy Ramirez", "Paolo Diaz"]),
    ("Phishing Resistance Training Outcomes Among University Staff",
     "Cybersecurity", RecordTypeName.THESIS_RESEARCH, 2024, False, None, False, False, "CCS",
     ["Karl Tan"]),
    ("Vision-Based Ripeness Grading for Smallholder Mango Farms",
     "Agriculture Technology", RecordTypeName.PROJECT, 2023, True, (IpKind.PATENT, IpFiling.FOR_APPLICATION), True, False, "CCS",
     ["Elena Reyes", "Ivan Santos"]),
    ("Blockchain-Backed Academic Credential Verification",
     "Cybersecurity", RecordTypeName.PROJECT, 2026, True, (IpKind.PATENT, IpFiling.REVIEWED), True, False, "CCS",
     ["Noel Abad"]),
    ("Community Waste-to-Energy Feasibility in Metro Cebu",
     "Clean Energy", RecordTypeName.THESIS_RESEARCH, 2023, False, None, False, True, "CEA",
     ["Grace Lim", "Miguel Torres"]),
]

ABSTRACT = (
    "This study investigates {topic} within the context of Cebu Institute of "
    "Technology - University's institutional research programme. The work "
    "documents the design, implementation and evaluation of the proposed "
    "approach, reporting measured outcomes against a baseline and discussing "
    "the implications for adoption across the university and its partner "
    "communities. Limitations and directions for further work are outlined."
)

#: Titles are the idempotency key, so they must be stable and unmistakable.
_PREFIX = "[DEMO]"

FLAGSHIP_TITLE = f"{_PREFIX} Declined by IERC, ITSO and KTTO preserved"
RESUBMITTED_TITLE = f"{_PREFIX} Resubmitted, ITSO and KTTO preserved"
NEW_MODEL_TITLE = f"{_PREFIX} Thesis at its Adviser, ready to accept and send to RDCO"
IN_RDCO_POOL_TITLE = f"{_PREFIX} Thesis in RDCO's pool, Adviser suggests ITSO and IERC"
RDCO_DECIDES_EARLY_TITLE = f"{_PREFIX} Project with IERC and KTTO still reviewing, RDCO can decide"
AT_RDCO_TITLE = f"{_PREFIX} Thesis ITSO cleared, RDCO's turn to decide"
PROPOSAL_AT_ADVISER_TITLE = f"{_PREFIX} Proposal at its Adviser, ready to accept or reject"
AWAITING_DOCUMENT_TITLE = f"{_PREFIX} Adviser requested a supporting document"

#: Every paper starts embargoed (ADR-052, amended for IR-882), and decision 16
#: as amended leaves some submitted papers Active and releases the rest, so both
#: paths can be shown. This one is in front of RDCO, which can't publish it until
#: it is released, and carries a date always ahead, so it never reads as overdue.
EMBARGOED_TITLE = AT_RDCO_TITLE
EMBARGO_DAYS_AHEAD = 365
#: Active with no date, at its Adviser, who can add a date or release it.
UNDATED_EMBARGO_TITLE = AWAITING_DOCUMENT_TITLE
STAYS_EMBARGOED = (EMBARGOED_TITLE, UNDATED_EMBARGO_TITLE)


class Command(BaseCommand):
    help = "Seed demo accounts, the Discover catalogue, and every pipeline state (IR-227)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--password", default=PASSWORD,
            help=f"Password for every demo account (default: {PASSWORD}).",
        )
        parser.add_argument(
            "--force", action="store_true",
            help="Seed even when DEBUG is off. These are known-password accounts.",
        )
        parser.add_argument(
            "--accounts-only", action="store_true",
            help="Seed the eleven accounts and stop. Replaces seed_demo_users.py.",
        )

    def handle(self, *args, **options):
        if not settings.DEBUG and not options["force"]:
            raise CommandError(
                "refusing to seed demo accounts with DEBUG off -- these have a "
                "known password. Pass --force if you are certain this is not "
                "production."
            )

        self.password = options["password"]
        users = self._seed_accounts()

        if not options["accounts_only"]:
            from apps.reviews.models import Turnaround

            for party in ("adviser", "itso", "ierc", "ktto", "rdco"):
                Turnaround.objects.get_or_create(party=party, defaults={"working_days": 5})
            self.stdout.write("Demo turnaround: 5 working days per unconfigured party (demonstration only).")
            self._seed_classifications()
            self._seed_catalogue(users)
            self._seed_workflow(users)
            self._settle_papers_seeded_earlier()
            self._answer_papers_seeded_earlier()

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("Demo data ready."))
        self.stdout.write(f"  Every account signs in at /login with: {self.password}")
        if not options["accounts_only"]:
            self.stdout.write(f"  Drive the preservation demo on: '{FLAGSHIP_TITLE}'")
            self.stdout.write("    (upload a document as the student first -- resubmission requires one)")
            self.stdout.write(f"  Already-preserved badges render on: '{RESUBMITTED_TITLE}'")
            self.stdout.write(f"  Pick the offices as RDCO on: '{IN_RDCO_POOL_TITLE}'")
            self.stdout.write(f"  Decide early as RDCO on: '{RDCO_DECIDES_EARLY_TITLE}'")
            self.stdout.write(f"  Under embargo until a date, so RDCO can't publish it: '{EMBARGOED_TITLE}'")
            self.stdout.write(f"  Under embargo with no date, for the Adviser to release: '{UNDATED_EMBARGO_TITLE}'")

    # -- phase 1: accounts -------------------------------------------------

    def _seed_accounts(self) -> dict[str, User]:
        users: dict[str, User] = {}
        for email, first, last, role_name in ROLE_ACCOUNTS:
            users[role_name] = self._seed_account(email, first, last, role_name, coordinator=False)
        # Not added to `users`: the workflow below acts as the plain members.
        for email, first, last, role_name in COORDINATOR_ACCOUNTS:
            self._seed_account(email, first, last, role_name, coordinator=True)

        admin, created = User.objects.get_or_create(
            email=ADMIN_EMAIL, defaults={"first_name": "Iris", "last_name": "Admin"},
        )
        admin.role = Role.objects.get_or_create(name=RoleName.SYSTEM_ADMIN)[0]
        admin.is_office_coordinator = False
        admin.is_staff = True
        admin.is_superuser = True
        admin.is_verified = True
        admin.is_active = True
        admin.set_password(self.password)
        admin.tours_seen = list(TOUR_KEYS)
        admin.save()
        self._answer_notice_yes(admin)
        self._report(created, f"{ADMIN_EMAIL:26} System Admin, and a Django superuser")

        return users

    def _seed_account(self, email, first, last, role_name, *, coordinator) -> User:
        role = Role.objects.get_or_create(name=role_name)[0]
        user, created = User.objects.get_or_create(
            email=email, defaults={"first_name": first, "last_name": last},
        )
        user.first_name = first
        user.last_name = last
        user.role = role
        user.is_office_coordinator = coordinator
        user.is_verified = True   # LoginView rejects unverified accounts
        user.is_active = True
        user.is_locked = False
        user.consent_given = True
        user.set_password(self.password)
        user.tours_seen = list(TOUR_KEYS)
        user.save()
        self._answer_notice_yes(user)
        label = f"role={role_name}" + (" coordinator" if coordinator else "")
        self._report(created, f"{email:26} {label}")
        return user

    def _answer_notice_yes(self, user: User) -> None:
        """Test data answers Yes (ADR-054 decision 18), so a demo account is never
        blocked at the data notice. A real answer is written, history and audit
        row included, and a re-run restores a Yes the demo changed to No.
        """
        number = current_notice_number()
        if number is None:
            return
        if user.answered_notice_version != number or user.ai_consent is not True:
            answer_notice(user, notice_version=number, ai_consent=True)

    # -- phase 2: reference data -------------------------------------------

    def _seed_classifications(self):
        for name in CLASSIFICATIONS:
            Classification.objects.get_or_create(name=name)
        self.stdout.write(f"  classifications: {Classification.objects.count()}")

    def _catalogue_owner(self, college_code, first, last) -> User:
        """A verified student whose course sits under `college_code`."""
        college = College.objects.filter(code=college_code).first()
        course = Course.objects.filter(department__college=college).first() if college else None

        email = f"{first.lower()}.{last.lower()}@iris.test"
        user, _ = User.objects.get_or_create(
            email=email, defaults={"first_name": first, "last_name": last}
        )
        user.first_name = first
        user.last_name = last
        user.role = Role.objects.get_or_create(name=RoleName.STUDENT)[0]
        user.is_verified = True
        user.consent_given = True
        user.set_password(self.password)
        user.tours_seen = list(TOUR_KEYS)
        user.save()
        self._answer_notice_yes(user)

        if course:
            StudentProfile.objects.update_or_create(user=user, defaults={"course": course})
        return user

    # -- phase 3: the Discover catalogue -----------------------------------

    def _seed_catalogue(self, users):
        """Published records: the Adviser sends each to RDCO, which publishes it (ADR-047)."""
        from apps.reviews import seats
        from apps.reviews.decisions import PUBLISH, decide, decision_token
        from apps.reviews.models import RecordAssignment
        from apps.reviews.routing import accept_and_route

        adviser, rdco = users[RoleName.ADVISER], users[RoleName.RDCO]
        for (title, classification_name, type_name, year, is_ip, ip_document,
             commercial, extension, college_code, author_names) in CATALOGUE:

            existing = Record.objects.filter(title=title).first()
            if existing is not None:
                # A database seeded before IR-1356 had a hand-set IP type; give
                # it the IP document that now carries the label.
                self._seed_ip_document(existing, ip_document, users[RoleName.ITSO])
                self.stdout.write(f"  = {title[:58]} (already seeded)")
                continue

            first, last = author_names[0].split()[0], author_names[0].split()[-1]
            owner = self._catalogue_owner(college_code, first, last)

            record = Record.objects.create(
                title=title,
                origin=Record.Origin.SYNTHETIC,
                abstract=ABSTRACT.format(topic=classification_name.lower()),
                classification=Classification.objects.filter(name=classification_name).first(),
                record_type=RecordType.objects.get_or_create(name=type_name)[0],
                year_accomplished=year,
                is_ip=is_ip,
                for_commercialization=commercial,
                community_extension=extension,
                added_by=owner,
                adviser=adviser,
                pipeline_status=lifecycle.INITIAL_STATUS,
            )
            RecordOwner.objects.create(record=record, user=owner, is_primary=True)
            store_on_new_draft(record, owner)
            Author.objects.bulk_create([Author(record=record, name=n) for n in author_names])

            entry = self._submit(record, owner)
            seats.open_review(entry.seats.get(), adviser)
            accept_and_route(
                record, adviser, to=[{"party": "rdco", "nominees": [rdco.pk]}],
                reason="Ready for publication.",
            )
            rdco_assignment = RecordAssignment.objects.get(record=record, party="rdco", state="active")
            seats.open_review(rdco_assignment.seats.get(reviewer=rdco), rdco)
            decide(record, rdco, outcome=PUBLISH, token=decision_token(record))
            self._seed_ip_document(record, ip_document, users[RoleName.ITSO])
            self._done(record)

    def _seed_ip_document(self, record, ip_document, itso):
        """The paper's IP document, sent, with ITSO's status on it (IR-1356). Idempotent."""
        from apps.documents.models import IpDocumentStatus

        if ip_document is None or IpDocumentStatus.objects.filter(record=record).exists():
            return
        kind, state = ip_document
        slot = UploadSlot.objects.filter(
            record_type=record.record_type, record__isnull=True, hidden_at__isnull=True, ip_kind=kind,
        ).order_by("position", "pk").first()
        if slot is None:
            return
        if not RecordUpload.objects.filter(record=record, slot=slot).exists():
            RecordUpload.objects.create(
                record=record, slot=slot, file=f"documents/demo-{kind}.pdf", uploaded_by=record.added_by,
            )
        IpDocumentStatus.objects.create(record=record, slot=slot, state=state, set_by=itso, set_at=timezone.now())
        from apps.documents.ip_documents import refresh_public_kinds

        refresh_public_kinds(record)

    # -- phase 4: one record per workflow state ----------------------------

    def _seed_workflow(self, users):
        for scenario in (
            self._scenario_draft,
            self._scenario_approved,
            self._scenario_completed,
            self._scenario_rejected,
            self._scenario_declined_preserving_peers,
            self._scenario_resubmitted_with_preserved_clearances,
            self._scenario_new_model_at_adviser,
            self._scenario_awaiting_document,
            self._scenario_new_model_at_rdco,
            self._scenario_in_rdco_pool,
            self._scenario_rdco_decides_early,
            self._scenario_new_model_proposal_at_adviser,
        ):
            scenario(users)

    def _make(self, title, type_name, owner, **extra) -> Record | None:
        """Create a draft, or return None when this scenario is already seeded.

        Returning None rather than the existing record is deliberate: a caller
        that got the record back could drive it through the pipeline a second
        time, which on an already-advanced record raises
        `InvalidPipelineTransition` and breaks idempotency.
        """
        full_title = title if title.startswith(_PREFIX) else f"{_PREFIX} {title}"
        if Record.objects.filter(title=full_title).exists():
            self.stdout.write(f"  = {full_title} (already seeded)")
            return None

        record = Record.objects.create(
            title=full_title,
            origin=Record.Origin.SYNTHETIC,
            abstract=(
                "Seeded by manage.py seed_demo to demonstrate this pipeline "
                "state. Not a real disclosure."
            ),
            record_type=RecordType.objects.get_or_create(name=type_name)[0],
            added_by=owner,
            pipeline_status=lifecycle.INITIAL_STATUS,
            **extra,
        )
        RecordOwner.objects.create(record=record, user=owner, is_primary=True)
        # As the API does: the draft keeps its Contact person's AI answer, which
        # `_answer_notice_yes` made a Yes (ADR-054 decisions 10 and 18, IR-791).
        store_on_new_draft(record, owner)
        return record

    def _submit(self, record: Record, owner: User):
        """Submit through the same adviser-first service as the API."""
        from apps.reviews.routing import enter_at_adviser

        # Submitting asks no consent (ADR-054, IR-791): the draft already keeps
        # its Contact person's answer.
        entry = enter_at_adviser(record, owner)
        self._settle_embargo(record)
        return entry

    def _settle_embargo(self, record: Record) -> None:
        """
        What the Adviser would do: date the one paper RDCO is shown, leave the
        undated one Active, and release every other. As the Adviser, because only
        the Adviser or RDCO set a date or release (ADR-052 §5-6, amended for IR-882).
        """
        if record.title == EMBARGOED_TITLE:
            until = timezone.localdate() + timedelta(days=EMBARGO_DAYS_AHEAD)
            set_embargo(record, until, actor=record.adviser)
        elif record.title not in STAYS_EMBARGOED:
            mark_released(record, actor=record.adviser)

    def _settle_papers_seeded_earlier(self):
        """
        Settle this command's own papers that an older run left embargoed.

        A second run creates nothing, so without this a database seeded before
        IR-882 would keep papers it meant to show as released out of Ask IRIS.
        Only papers still embargoed with no date set and never released: a date
        someone set, or a released paper held again, is left as it is. Named by
        title and origin together, so nothing from anywhere else is released. The
        draft stays as it is.
        """
        catalogue = [entry[0] for entry in CATALOGUE]
        earlier = (
            Record.objects.filter(
                Q(title__startswith=_PREFIX) | Q(title__in=catalogue),
                origin=Record.Origin.SYNTHETIC,
                is_embargoed=True, embargo_date_set_at__isnull=True,
            )
            .exclude(pipeline_status=PipelineStatus.DRAFT)
            .select_related("added_by")
        )
        for record in earlier.select_related("adviser"):
            if record.title == UNDATED_EMBARGO_TITLE:
                continue  # already as it should be; say nothing about it
            self._settle_embargo(record)
            self.stdout.write(f"  ~ {record.title[:58]} (embargo settled)")

    def _answer_papers_seeded_earlier(self):
        """
        Give this command's own papers from before IR-791 their Yes.

        A paper created before `Record.ai_consent` existed stores no answer, so the
        gate refuses it, and a second run creates nothing to replace it. Test data
        answers Yes (ADR-054 decision 18). Only papers storing no answer, named by
        title and origin together as above: a stored No is someone's answer and stays.
        """
        catalogue = [entry[0] for entry in CATALOGUE]
        answered = Record.objects.filter(
            Q(title__startswith=_PREFIX) | Q(title__in=catalogue),
            origin=Record.Origin.SYNTHETIC, ai_consent__isnull=True,
        ).update(ai_consent=True)
        if answered:
            self.stdout.write(f"  ~ {answered} paper(s) seeded earlier now keep a Yes")

    @transaction.atomic
    def _scenario_draft(self, users):
        record = self._make(
            "Draft, never submitted", RecordTypeName.THESIS_RESEARCH, users[RoleName.STUDENT]
        )
        if record:
            self._done(record)

    @transaction.atomic
    def _scenario_approved(self, users):
        from apps.reviews import seats
        from apps.reviews.decisions import ACCEPT, decide, decision_token

        student, adviser = users[RoleName.STUDENT], users[RoleName.ADVISER]
        record = self._make(
            "Proposal approved by adviser", RecordTypeName.PROPOSAL, student,
            adviser=adviser,
        )
        if record:
            entry = self._submit(record, student)
            seats.open_review(entry.seats.get(), adviser)
            decide(record, adviser, outcome=ACCEPT, token=decision_token(record))
            self._done(record)

    @transaction.atomic
    def _scenario_completed(self, users):
        from apps.reviews import seats
        from apps.reviews.decisions import KEEP_UNLISTED, decide, decision_token
        from apps.reviews.models import RecordAssignment
        from apps.reviews.office_review import CLEARED, record_office_review
        from apps.reviews.routing import accept_and_route, route

        student, adviser, ktto, rdco = (
            users[RoleName.STUDENT], users[RoleName.ADVISER],
            users[RoleName.KTTO], users[RoleName.RDCO],
        )
        record = self._make(
            "Project kept unlisted after KTTO", RecordTypeName.PROJECT, student,
            adviser=adviser, for_commercialization=True,
        )
        if record:
            entry = self._submit(record, student)
            seats.open_review(entry.seats.get(), adviser)
            accept_and_route(
                record, adviser, to=[{"party": "rdco", "nominees": [rdco.pk]}],
                reason="RDCO should assess which institutional reviews are needed.",
            )
            rdco_assignment = RecordAssignment.objects.get(record=record, party="rdco", state="active")
            seats.open_review(rdco_assignment.seats.get(reviewer=rdco), rdco)
            route(record, rdco, to=[{"party": "ktto", "nominees": [ktto.pk]}], reason="Commercialisation review.")
            assignment = RecordAssignment.objects.get(record=record, party="ktto", state="active")
            seats.open_review(assignment.seats.get(reviewer=ktto), ktto)
            record_office_review(record, ktto, outcome=CLEARED, comment="Assessment complete.")
            rdco_assignment = RecordAssignment.objects.get(record=record, party="rdco", state="active")

            decide(record, rdco, outcome=KEEP_UNLISTED, token=decision_token(record))
            self._done(record)

    @transaction.atomic
    def _scenario_rejected(self, users):
        """A Proposal's Adviser rejects it after opening the review."""
        from apps.reviews import seats
        from apps.reviews.decisions import REJECT, decide, decision_token

        student, adviser = users[RoleName.STUDENT], users[RoleName.ADVISER]
        record = self._make(
            "Proposal rejected by adviser", RecordTypeName.PROPOSAL,
            student, adviser=adviser,
        )
        if record:
            entry = self._submit(record, student)
            seats.open_review(entry.seats.get(), adviser)
            decide(
                record, adviser, outcome=REJECT,
                comment="Out of scope for institutional disclosure.",
                token=decision_token(record),
            )
            self._done(record)

    def _drive_to_ierc_decline(self, title, users) -> Record | None:
        """Two offices clear; IERC asks for a revision on the new model."""
        from apps.reviews import seats
        from apps.reviews.models import RecordAssignment
        from apps.reviews.office_review import CLEARED, record_office_review
        from apps.reviews.revisions import request_revision
        from apps.reviews.routing import accept_and_route, route

        student, adviser = users[RoleName.STUDENT], users[RoleName.ADVISER]
        record = self._make(
            title, RecordTypeName.PROJECT, student, adviser=adviser,
            requires_ethics_review=True, for_commercialization=True,
        )
        if not record:
            return None

        entry = self._submit(record, student)
        seats.open_review(entry.seats.get(), adviser)
        rdco = users[RoleName.RDCO]
        accept_and_route(record, adviser, to=[{"party": "rdco", "nominees": [rdco.pk]}], reason="Institutional review.")
        rdco_assignment = RecordAssignment.objects.get(record=record, party="rdco", state="active")
        seats.open_review(rdco_assignment.seats.get(reviewer=rdco), rdco)
        route(
            record, rdco,
            to=[{"party": str(party), "nominees": [users[role].pk]} for party, role in (
                (Office.ITSO, RoleName.ITSO),
                (Office.IERC, RoleName.IERC),
                (Office.KTTO, RoleName.KTTO),
            )],
            reason="The project needs IP, ethics and commercialisation review.",
        )
        for office, role, comment in (
            (Office.ITSO, RoleName.ITSO, "IP review complete; nothing to file before publishing."),
            (Office.KTTO, RoleName.KTTO, "Commercialisation potential noted."),
        ):
            reviewer = users[role]
            assignment = RecordAssignment.objects.get(record=record, party=office, state="active")
            seats.open_review(assignment.seats.get(reviewer=reviewer), reviewer)
            record_office_review(record, reviewer, outcome=CLEARED, comment=comment)
        ierc = users[RoleName.IERC]
        assignment = RecordAssignment.objects.get(record=record, party=Office.IERC, state="active")
        seats.open_review(assignment.seats.get(reviewer=ierc), ierc)
        request_revision(
            record, ierc, reason="Consent form for human participants is missing. Please attach it.",
        )
        return record

    @transaction.atomic
    def _scenario_declined_preserving_peers(self, users):
        """**The demo you drive.** ADR-003's contribution, waiting to be triggered.

        Sits in `awaiting_resubmission`. Submit a new version and IERC alone resets while ITSO and
        KTTO survive. Under the `RESTART_ALL` policy (IR-137/ADR-004) the same
        record resets all three, which is the comparison the evaluation makes.
        """
        record = self._drive_to_ierc_decline(FLAGSHIP_TITLE, users)
        if record:
            self._done(record)

    @transaction.atomic
    def _scenario_resubmitted_with_preserved_clearances(self, users):
        """**The demo you look at.** The same case, already resubmitted.

        Replaces `seed_demo_clearances.py`, which built this shape by hand and
        backdated `Review.created_at` and `RecordClearance.updated_at` past the
        ORM. It also never set `last_resubmitted_at` -- and that is what
        `preserved` is derived from (IR-139), so the badge it advertised may not
        have rendered at all. Here the resubmission is real, so the badge is a
        consequence of the rule rather than an imitation of it.
        """
        record = self._drive_to_ierc_decline(RESUBMITTED_TITLE, users)
        if not record:
            return

        owner = users[RoleName.STUDENT]
        # A new version requires a document uploaded since the request. The
        # lookup is for the type-level slot: another record's ad-hoc "Other"
        # slot can carry the same name and type (IR-348).
        # Optional and last, as RDCO would add it on Setup (ADR-063, IR-971):
        # the model's default would label it Required at the top of the list.
        from apps.documents.setup import listed_slots

        last = listed_slots(record.record_type_id).order_by("-position").values_list("position", flat=True).first()
        slot, _ = UploadSlot.objects.get_or_create(
            name="Revised ethics consent form", record_type=record.record_type,
            record=None, defaults={"is_required": False, "position": (last or 0) + 1},
        )
        RecordUpload.objects.create(
            record=record, slot=slot, file="documents/demo-revised-consent.pdf",
            uploaded_by=owner,
        )
        from apps.reviews.new_version import submit_new_version

        submit_new_version(record, owner)
        self._done(record)

    @transaction.atomic
    def _scenario_awaiting_document(self, users):
        """An owner has an open document request from the assigned Adviser."""
        from apps.documents.requests import ItemSpec, create_request, requesting_party

        student, adviser = users[RoleName.STUDENT], users[RoleName.ADVISER]
        record = self._make(
            AWAITING_DOCUMENT_TITLE, RecordTypeName.THESIS_RESEARCH, student,
            adviser=adviser,
        )
        if record:
            self._submit(record, student)
            party = requesting_party(record, adviser, "adviser")
            create_request(
                record, adviser, party=party,
                message="Please attach the signed adviser endorsement.",
                specs=[ItemSpec(slot=None, label="Signed adviser endorsement")],
            )
            self._done(record)

    @transaction.atomic
    def _scenario_new_model_at_adviser(self, users):
        """
        A Thesis/Research on the adviser-first model, at its Adviser (IR-261).

        Entered through `routing.enter_at_adviser`, as every submission is.
        This one is where *Accept & send to RDCO…* is demoed (as adviser@iris.test).
        """
        record = self._make(
            NEW_MODEL_TITLE, RecordTypeName.THESIS_RESEARCH, users[RoleName.STUDENT],
            adviser=users[RoleName.ADVISER], is_ip=True,
        )
        if record:
            self._submit(record, users[RoleName.STUDENT])
            self._done(record)

    @transaction.atomic
    def _scenario_new_model_proposal_at_adviser(self, users):
        """
        A Proposal on the adviser-first model, at its Adviser (IR-271). Entered
        through `routing.enter_at_adviser`; adviser@iris.test opens the review and
        demos *Accept* and *Reject*, which a Proposal's Adviser alone decides.
        """
        student = users[RoleName.STUDENT]
        record = self._make(
            PROPOSAL_AT_ADVISER_TITLE, RecordTypeName.PROPOSAL, student,
            adviser=users[RoleName.ADVISER],
        )
        if record:
            self._submit(record, student)
            self._done(record)

    @transaction.atomic
    def _scenario_new_model_at_rdco(self, users):
        """
        A Thesis/Research with RDCO's review open after ITSO cleared it.

        The Adviser sends it to RDCO; RDCO requests ITSO's review. Office
        completion leaves RDCO's existing turn open, ready for a Decision.
        """
        from apps.reviews import seats
        from apps.reviews.models import RecordAssignment, ReviewerSeat
        from apps.reviews.office_review import CLEARED, record_office_review
        from apps.reviews.routing import accept_and_route, route

        student, adviser, itso = (
            users[RoleName.STUDENT], users[RoleName.ADVISER], users[RoleName.ITSO],
        )
        record = self._make(
            AT_RDCO_TITLE, RecordTypeName.THESIS_RESEARCH, student,
            adviser=adviser,
        )
        if not record:
            return
        entry = self._submit(record, student)
        seats.open_review(entry.seats.get(), adviser)
        rdco = users[RoleName.RDCO]
        accept_and_route(record, adviser, to=[{"party": "rdco", "nominees": [rdco.pk]}], reason="The sensor fusion method may be patentable.")
        rdco_assignment = RecordAssignment.objects.get(record=record, party="rdco", state="active")
        seats.open_review(rdco_assignment.seats.get(reviewer=rdco), rdco)
        route(record, rdco, to=[{"party": "itso", "nominees": [itso.pk]}], reason="Check the sensor fusion method for patentability.")
        seat = ReviewerSeat.objects.get(
            assignment__record=record, assignment__party="itso", reviewer=itso,
        )
        seats.open_review(seat, itso)
        record_office_review(
            record, itso, outcome=CLEARED,
            comment="IP review complete; nothing to file before publishing.",
        )
        self._done(record)

    @transaction.atomic
    def _scenario_in_rdco_pool(self, users):
        """
        RDCO's first step (ADR-047 §1): a Thesis/Research nobody at RDCO has
        claimed yet. The author flagged KTTO and the Adviser suggests ITSO and
        IERC, so rdco@iris.test claims it and picks the offices. A suggestion
        requests nothing, so no office holds it yet.
        """
        from apps.reviews import seats
        from apps.reviews.routing import accept_and_route

        student, adviser = users[RoleName.STUDENT], users[RoleName.ADVISER]
        record = self._make(
            IN_RDCO_POOL_TITLE, RecordTypeName.THESIS_RESEARCH, student,
            adviser=adviser, for_commercialization=True,
        )
        if record:
            entry = self._submit(record, student)
            seats.open_review(entry.seats.get(), adviser)
            accept_and_route(
                record, adviser, to=[{"party": "rdco"}],
                reason="The method may be patentable, and the study involved human participants.",
                suggested_offices=["itso", "ierc"],
            )
            self._done(record)

    @transaction.atomic
    def _scenario_rdco_decides_early(self, users):
        """
        RDCO deciding with work still open (ADR-047 §3 and §5). RDCO asked one
        ITSO officer, IERC's whole office and two KTTO officers. ITSO recorded a
        finding, and IERC and KTTO have not finished. rdco@iris.test's Decision
        dialog names both offices and the finding before anything closes.
        """
        from apps.reviews import seats
        from apps.reviews.models import RecordAssignment
        from apps.reviews.office_review import FINDING, record_office_review
        from apps.reviews.routing import accept_and_route, route

        student, adviser, rdco, itso, ktto = (
            users[RoleName.STUDENT], users[RoleName.ADVISER], users[RoleName.RDCO],
            users[RoleName.ITSO], users[RoleName.KTTO],
        )
        record = self._make(
            RDCO_DECIDES_EARLY_TITLE, RecordTypeName.PROJECT, student, adviser=adviser,
            requires_ethics_review=True, for_commercialization=True,
        )
        if not record:
            return
        entry = self._submit(record, student)
        seats.open_review(entry.seats.get(), adviser)
        accept_and_route(
            record, adviser, to=[{"party": "rdco", "nominees": [rdco.pk]}],
            reason="Ready for institutional review.",
        )
        rdco_assignment = RecordAssignment.objects.get(record=record, party="rdco", state="active")
        seats.open_review(rdco_assignment.seats.get(reviewer=rdco), rdco)
        ktto_coordinator = User.objects.get(email="ktto.coordinator@iris.test")
        route(
            record, rdco,
            to=[
                {"party": "itso", "nominees": [itso.pk]},
                {"party": "ierc"},
                {"party": "ktto", "nominees": [ktto.pk, ktto_coordinator.pk]},
            ],
            reason="The project needs IP, ethics and commercialisation review.",
        )
        itso_assignment = RecordAssignment.objects.get(record=record, party="itso", state="active")
        seats.open_review(itso_assignment.seats.get(reviewer=itso), itso)
        record_office_review(
            record, itso, outcome=FINDING,
            comment="The reported results could not be reproduced from the method described.",
        )
        self._done(record)

    # -- output ------------------------------------------------------------

    def _done(self, record: Record):
        record.refresh_from_db()
        self.stdout.write(
            self.style.SUCCESS(f"  + {record.title[:58]} -> {record.pipeline_status}")
        )

    def _report(self, created: bool, line: str):
        style = self.style.SUCCESS if created else self.style.NOTICE
        self.stdout.write(style(f"  {'+' if created else '='} {line}"))
