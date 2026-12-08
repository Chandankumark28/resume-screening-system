"""Shared fixtures for the Django test-suite.

AI calls run the real FastAPI app in-process (AI_SERVICE_MODE=inprocess) so the
tests exercise the true parsing/ML code without needing a second server.
"""
from pathlib import Path

from django.conf import settings
from django.test import override_settings
from rest_framework.test import APITestCase

from authentication.models import User
from candidates.models import CandidateProfile
from jobs.models import Job, JobSkill, Skill
from recruiters.models import RecruiterProfile

SAMPLES = Path(settings.PROJECT_ROOT) / "data" / "sample" / "resumes"
TEST_PASSWORD = "Str0ng-test-pass!"  # test-only credential, used against the throw-away test database


@override_settings(AI_SERVICE_MODE="inprocess")
class BaseAPITest(APITestCase):
    def make_candidate(self, email="cand@test.local", name="Test Candidate"):
        user = User.objects.create_user(email=email, password=TEST_PASSWORD, role="candidate")
        CandidateProfile.objects.create(user=user, full_name=name)
        return user

    def make_recruiter(self, email="rec@test.local", company="Acme Test Co"):
        user = User.objects.create_user(email=email, password=TEST_PASSWORD, role="recruiter")
        RecruiterProfile.objects.create(user=user, full_name="Test Recruiter", company_name=company)
        return user

    def make_job(self, recruiter_user, title="Backend Developer", required=("python", "django", "mysql"),
                 preferred=("docker",), category="Backend Developer", min_exp=2):
        job = Job.objects.create(recruiter=recruiter_user.recruiter_profile, title=title, company="Acme Test Co",
                                 description=f"We need a {title} with {', '.join(required)} experience.",
                                 category=category, location="Remote", min_experience=min_exp)
        for s in required:
            JobSkill.objects.create(job=job, skill=Skill.objects.get_or_create(name=s)[0], importance="required")
        for s in preferred:
            JobSkill.objects.create(job=job, skill=Skill.objects.get_or_create(name=s)[0], importance="preferred")
        return job

    def login(self, user):
        res = self.client.post("/api/auth/login/", {"email": user.email, "password": TEST_PASSWORD}, format="json")
        assert res.status_code == 200, res.content
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        return res.data

    def upload(self, filename):
        with open(SAMPLES / filename, "rb") as fh:
            return self.client.post("/api/resumes/", {"file": fh}, format="multipart")
