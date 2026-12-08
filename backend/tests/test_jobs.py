from jobs.models import Job

from .base import BaseAPITest

JOB = {"title": "Data Analyst", "description": "Analyse data with SQL and Python.", "category": "Data Analyst",
       "location": "Pune", "min_experience": 1, "salary_min": 500000, "salary_max": 800000,
       "required_skills": ["SQL", "Python ", "pandas"], "preferred_skills": ["tableau"]}


class JobCrudTests(BaseAPITest):
    def setUp(self):
        self.rec = self.make_recruiter()

    def test_recruiter_creates_job_with_skills(self):
        self.login(self.rec)
        res = self.client.post("/api/jobs/", JOB, format="json")
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(res.data["skills"]["required"], ["pandas", "python", "sql"])  # normalised
        self.assertEqual(res.data["company"], "Acme Test Co")  # defaults to recruiter's company

    def test_validation_errors(self):
        self.login(self.rec)
        bad = {**JOB, "salary_min": 900000, "salary_max": 100}
        self.assertEqual(self.client.post("/api/jobs/", bad, format="json").status_code, 400)
        no_skills = {**JOB, "required_skills": []}
        self.assertEqual(self.client.post("/api/jobs/", no_skills, format="json").status_code, 400)

    def test_candidate_cannot_create_job(self):
        self.login(self.make_candidate())
        self.assertEqual(self.client.post("/api/jobs/", JOB, format="json").status_code, 403)

    def test_only_owner_can_edit_or_delete(self):
        job = self.make_job(self.rec)
        self.login(self.make_recruiter(email="other@test.local", company="Other"))
        self.assertEqual(self.client.patch(f"/api/jobs/{job.id}/", {"title": "Hacked"}, format="json").status_code, 403)
        self.assertEqual(self.client.delete(f"/api/jobs/{job.id}/").status_code, 403)
        self.login(self.rec)
        res = self.client.patch(f"/api/jobs/{job.id}/", {"title": "Senior Backend Developer", "required_skills": ["go"]}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["skills"]["required"], ["go"])
        self.assertEqual(self.client.delete(f"/api/jobs/{job.id}/").status_code, 204)
        self.assertFalse(Job.objects.filter(id=job.id).exists())

    def test_list_search_filter_and_pagination(self):
        for i in range(12):
            self.make_job(self.rec, title=f"Backend Developer {i}")
        self.make_job(self.rec, title="ML Engineer", required=("pytorch",), category="Machine Learning Engineer")
        inactive = self.make_job(self.rec, title="Old job")
        inactive.is_active = False
        inactive.save()
        self.login(self.make_candidate())
        res = self.client.get("/api/jobs/")
        self.assertEqual(res.data["count"], 13)  # inactive hidden from candidates
        self.assertEqual(len(res.data["results"]), 10)  # page size
        self.assertEqual(self.client.get("/api/jobs/?search=ML").data["count"], 1)
        self.assertEqual(self.client.get("/api/jobs/?category=Machine Learning Engineer").data["count"], 1)
        self.assertEqual(self.client.get("/api/jobs/?skill=pytorch").data["count"], 1)
        self.assertEqual(self.client.get(f"/api/jobs/{inactive.id}/").status_code, 404)
