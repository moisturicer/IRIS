"""
Research performance by college and department (IR-1388).

`GET /records/performance/`: the System Admin alone, counts only. A paper
counts once for each of its owners' departments and once per college; owners
with no department go under "No department on file"; drafts never count.
"""

from datetime import timedelta
from unittest import mock

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import AdviserProfile, College, Course, Department, Role, StudentProfile, User
from apps.audit.models import AuditEvent
from apps.records.models import Record, RecordOwner
from core.enums import PipelineStatus, RoleName

URL = reverse("research-performance")


class ResearchPerformanceTests(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.ccs = College.objects.create(name="Test College of Computing", code="T-CMP")
        cls.cea = College.objects.create(name="Test College of Engineering", code="T-ENG")
        cls.cs = Department.objects.create(name="Computer Science", code="T-CS", college=cls.ccs)
        cls.it = Department.objects.create(name="Information Technology", code="T-IT", college=cls.ccs)
        cls.ce = Department.objects.create(name="Civil Engineering", code="T-CE", college=cls.cea)
        cls.admin = cls.user("perf-sysadmin@cit.edu", RoleName.SYSTEM_ADMIN)
        cls.rdco = cls.user("perf-rdco@cit.edu", RoleName.RDCO)
        cls.cs_student = cls.student("perf-cs@cit.edu", cls.cs)
        cls.it_student = cls.student("perf-it@cit.edu", cls.it)
        cls.ce_student = cls.student("perf-ce@cit.edu", cls.ce)
        cls.no_course = cls.student("perf-none@cit.edu", None)
        cls.faculty = cls.user("perf-faculty@cit.edu", RoleName.ADVISER)
        AdviserProfile.objects.create(user=cls.faculty, department=cls.ce, college=cls.cea)

    @staticmethod
    def user(email, role):
        return User.objects.create_user(
            email=email, password="TestPass123!", is_verified=True, first_name="Test", last_name="User",
            role=Role.objects.get_or_create(name=role)[0],
        )

    @classmethod
    def student(cls, email, department):
        person = cls.user(email, RoleName.STUDENT)
        course = Course.objects.create(name=f"Course {email}", department=department) if department else None
        StudentProfile.objects.create(user=person, course=course)
        return person

    def paper(self, *owners, status=PipelineStatus.PUBLISHED, year=2025, title="A paper", **extra):
        record = Record.objects.create(title=title, pipeline_status=status, year_accomplished=year, **extra)
        for i, owner in enumerate(owners):
            RecordOwner.objects.create(record=record, user=owner, is_primary=(i == 0))
        return record

    def took(self, record, days):
        """Log a submission and a publication `days` apart, as the workflow writes them."""
        # The log is insert-only (IR-166), so each row is written at its time.
        start = timezone.now() - timedelta(days=days + 1)
        with mock.patch("django.utils.timezone.now", return_value=start):
            AuditEvent.objects.create(event_type=AuditEvent.SUBMITTED, record=record)
        with mock.patch("django.utils.timezone.now", return_value=start + timedelta(days=days)):
            AuditEvent.objects.create(event_type=AuditEvent.PUBLISHED, record=record)

    def report(self, **params):
        self.client.force_authenticate(self.admin)
        response = self.client.get(URL, params)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        return response.data

    def college(self, data, name):
        return next(c for c in data["colleges"] if c["name"] == name)

    def department(self, data, college, name):
        return next(d for d in self.college(data, college)["departments"] if d["name"] == name)

    def test_only_the_system_admin_may_read_it(self):
        for who in (self.rdco, self.cs_student, self.faculty):
            with self.subTest(who=who.email):
                self.client.force_authenticate(who)
                self.assertEqual(self.client.get(URL).status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(URL).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_a_paper_counts_once_per_department_and_once_per_college(self):
        self.paper(self.cs_student, self.it_student)

        data = self.report()

        self.assertEqual(self.college(data, "Test College of Computing")["published_papers"], 1)
        self.assertEqual(self.department(data, "Test College of Computing", "Computer Science")["published_papers"], 1)
        self.assertEqual(self.department(data, "Test College of Computing", "Information Technology")["published_papers"], 1)
        self.assertEqual(data["papers"], 1)

    def test_a_faculty_owner_counts_through_their_adviser_profile(self):
        self.paper(self.faculty)

        data = self.report()

        self.assertEqual(self.department(data, "Test College of Engineering", "Civil Engineering")["published_papers"], 1)

    def test_an_owner_with_no_department_counts_under_no_department_on_file(self):
        self.paper(self.no_course)
        self.paper(self.cs_student, self.no_course)

        data = self.report()

        self.assertEqual(data["no_department"]["name"], "No department on file")
        self.assertEqual(data["no_department"]["published_papers"], 2)
        self.assertEqual(self.college(data, "Test College of Computing")["published_papers"], 1)

    def test_each_measure_and_the_ranking(self):
        self.paper(self.ce_student)
        self.paper(self.ce_student)
        self.paper(self.cs_student, status=PipelineStatus.IN_REVIEW, is_ip=True, for_commercialization=True)
        self.paper(self.cs_student, is_ip=True)

        data = self.report()

        self.assertEqual([c["name"] for c in data["colleges"]],
                         ["Test College of Engineering", "Test College of Computing"])
        ccs = self.college(data, "Test College of Computing")
        self.assertEqual(
            (ccs["published_papers"], ccs["papers_in_review"], ccs["ip_flagged"], ccs["commercialization_flagged"]),
            (1, 1, 2, 1),
        )

    def test_drafts_and_deleted_papers_never_count(self):
        self.paper(self.cs_student, status=PipelineStatus.DRAFT)
        self.paper(self.cs_student, is_deleted=True)

        data = self.report()

        self.assertEqual(data["papers"], 0)
        self.assertEqual(data["colleges"], [])

    def test_a_year_narrows_to_papers_completed_that_year(self):
        self.paper(self.cs_student, year=2024)
        self.paper(self.cs_student, year=2025)

        data = self.report(year=2024)

        self.assertEqual(data["years"], [2025, 2024])
        self.assertEqual(self.college(data, "Test College of Computing")["published_papers"], 1)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get(URL, {"year": "soon"}).status_code, status.HTTP_400_BAD_REQUEST)

    def test_a_median_shows_only_with_five_measured_papers(self):
        for days in (10, 20, 30, 40):
            self.took(self.paper(self.cs_student), days)
        self.paper(self.cs_student)  # imported: never submitted, so unmeasured

        few = self.college(self.report(), "Test College of Computing")
        self.assertIsNone(few["median_days_to_publish"])
        self.assertEqual(few["measured"], 4)

        self.took(self.paper(self.cs_student), 50)
        enough = self.college(self.report(), "Test College of Computing")
        self.assertEqual(enough["median_days_to_publish"], 30.0)
        self.assertEqual(enough["measured"], 5)

    def test_it_names_no_paper_and_no_person(self):
        self.paper(self.cs_student, title="A secret thesis title")

        response = self.report()

        self.assertNotIn("A secret thesis title", str(response))
        self.assertNotIn(self.cs_student.email, str(response))
