from applications.models import Application

from .base import BaseAPITest


class ApplicationFlowTests(BaseAPITest):
    def setUp(self):
        self.rec = self.make_recruiter()
        self.job = self.make_job(self.rec)
        self.cand = self.make_candidate()
        self.login(self.cand)
        self.upload("rohan_mehta.docx")

    def test_apply_scores_and_prevents_duplicates(self):
        res = self.client.post("/api/applications/", {"job": self.job.id, "cover_letter": "Hello"}, format="json")
        self.assertEqual(res.status_code, 201, res.content)
        self.assertIsNotNone(res.data["match_score"])
        self.assertGreater(res.data["match_score"], 40)
        dup = self.client.post("/api/applications/", {"job": self.job.id}, format="json")
        self.assertEqual(dup.status_code, 400)

    def test_cannot_apply_to_inactive_job(self):
        self.job.is_active = False
        self.job.save()
        self.assertEqual(self.client.post("/api/applications/", {"job": self.job.id}, format="json").status_code, 400)

    def test_candidate_cannot_change_status_but_can_withdraw(self):
        app_id = self.client.post("/api/applications/", {"job": self.job.id}, format="json").data["id"]
        self.assertEqual(self.client.patch(f"/api/applications/{app_id}/", {"status": "hired"}, format="json").status_code, 403)
        res = self.client.post(f"/api/applications/{app_id}/withdraw/")
        self.assertEqual(res.data["status"], "withdrawn")

    def test_recruiter_reviews_ranks_and_updates(self):
        app_id = self.client.post("/api/applications/", {"job": self.job.id}, format="json").data["id"]
        self.login(self.rec)
        applicants = self.client.get(f"/api/jobs/{self.job.id}/applicants/")
        self.assertEqual(applicants.data["count"], 1)
        ranking = self.client.post(f"/api/jobs/{self.job.id}/rank-candidates/", {"scope": "applicants"}, format="json")
        self.assertEqual(ranking.status_code, 200)
        self.assertEqual(ranking.data["ranking"][0]["full_name"], "Test Candidate")
        self.assertIn("python", ranking.data["ranking"][0]["matched_skills"])
        res = self.client.patch(f"/api/applications/{app_id}/", {"status": "shortlisted", "recruiter_notes": "Strong"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(Application.objects.get(id=app_id).status, "shortlisted")
        self.assertEqual(self.client.patch(f"/api/applications/{app_id}/", {"status": "withdrawn"}, format="json").status_code, 400)

    def test_other_recruiter_cannot_see_applicants(self):
        self.client.post("/api/applications/", {"job": self.job.id}, format="json")
        self.login(self.make_recruiter(email="x@test.local"))
        self.assertEqual(self.client.get(f"/api/jobs/{self.job.id}/applicants/").status_code, 403)
        self.assertEqual(self.client.get("/api/applications/").data["count"], 0)
