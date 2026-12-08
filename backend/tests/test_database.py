"""Database-level tests: constraints, cascades and indexes defined in the models."""
from django.db import IntegrityError, connection, transaction
from django.test import TestCase

from applications.models import Application
from authentication.models import User
from candidates.models import CandidateProfile, CandidateSkill
from jobs.models import Job, JobSkill, Skill
from recruiters.models import RecruiterProfile


class DatabaseTests(TestCase):
    def setUp(self):
        ru = User.objects.create_user(email="r@db.local", password=None, role="recruiter")
        self.rec = RecruiterProfile.objects.create(user=ru, full_name="R", company_name="C")
        cu = User.objects.create_user(email="c@db.local", password=None, role="candidate")
        self.cand = CandidateProfile.objects.create(user=cu, full_name="C")
        self.job = Job.objects.create(recruiter=self.rec, title="T", company="C", description="D")
        self.skill = Skill.objects.create(name="python")

    def test_table_names(self):
        tables = set(connection.introspection.table_names())
        for t in ["users", "candidate_profiles", "recruiter_profiles", "resumes", "skills", "candidate_skills", "jobs",
                  "job_skills", "applications", "job_recommendations", "model_predictions"]:
            self.assertIn(t, tables)

    def test_unique_constraints(self):
        Application.objects.create(candidate=self.cand, job=self.job)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Application.objects.create(candidate=self.cand, job=self.job)
        CandidateSkill.objects.create(candidate=self.cand, skill=self.skill)
        with self.assertRaises(IntegrityError), transaction.atomic():
            CandidateSkill.objects.create(candidate=self.cand, skill=self.skill)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Skill.objects.create(name="python")
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user(email="c@db.local", password=None)

    def test_cascade_delete(self):
        JobSkill.objects.create(job=self.job, skill=self.skill)
        Application.objects.create(candidate=self.cand, job=self.job)
        self.rec.user.delete()
        self.assertFalse(Job.objects.exists())
        self.assertFalse(JobSkill.objects.exists())
        self.assertFalse(Application.objects.exists())
        self.assertTrue(Skill.objects.exists())  # shared lookup table is kept

    def test_indexes_exist(self):
        with connection.cursor() as cur:
            constraints = connection.introspection.get_constraints(cur, "jobs")
        self.assertIn("idx_jobs_category", constraints)
        self.assertIn("idx_jobs_active_created", constraints)
