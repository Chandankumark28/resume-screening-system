from .base import BaseAPITest


class CandidateFeatureTests(BaseAPITest):
    def setUp(self):
        self.rec = self.make_recruiter()
        self.job = self.make_job(self.rec, required=("python", "django", "kubernetes"))
        self.cand = self.make_candidate()
        self.login(self.cand)
        self.upload("rohan_mehta.docx")

    def test_dashboard(self):
        d = self.client.get("/api/candidates/me/dashboard/").data
        self.assertEqual(d["stats"]["resumes"], 1)
        self.assertEqual(d["profile"]["predicted_category"], "Backend Developer")
        self.assertTrue(d["top_recommendations"])

    def test_skill_gap_for_job_and_market(self):
        gap = self.client.get(f"/api/candidates/me/skill-gap/?job_id={self.job.id}").data
        self.assertIn("kubernetes", gap["missing_required"])
        self.assertIn("python", gap["have"])
        self.assertAlmostEqual(gap["coverage_percent"], 66.7)
        market = self.client.get("/api/candidates/me/skill-gap/").data
        self.assertEqual(market["mode"], "market")
        self.assertEqual(self.client.get("/api/candidates/me/skill-gap/?job_id=99999").status_code, 404)

    def test_profile_update_and_manual_skills(self):
        res = self.client.patch("/api/candidates/me/", {"headline": "Backend dev", "manual_skills": ["GraphQL"]}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertIn("graphql", [s["name"] for s in res.data["skills"]])
        self.assertEqual(self.client.patch("/api/candidates/me/", {"years_experience": -3}, format="json").status_code, 400)

    def test_recommendations_and_predictions_endpoints(self):
        recs = self.client.get("/api/recommendations/")
        self.assertEqual(recs.status_code, 200)
        self.assertEqual(recs.data["results"][0]["job"]["id"], self.job.id)
        self.assertEqual(self.client.post("/api/recommendations/refresh/").data["generated"], 1)
        preds = self.client.get("/api/recommendations/predictions/?model_name=readiness_regressor").data
        self.assertEqual(preds["count"], 1)
        self.assertIn("disclaimer", preds["results"][0]["prediction"])

    def test_recruiter_search_and_detail(self):
        self.login(self.rec)
        res = self.client.get("/api/candidates/search/?skills=python,django,kubernetes")
        self.assertEqual(res.data["count"], 1)
        self.assertEqual(res.data["results"][0]["matched_skill_count"], 2)
        self.assertEqual(self.client.get("/api/candidates/search/?skills=python,kubernetes&match=all").data["count"], 0)
        cid = res.data["results"][0]["id"]
        detail = self.client.get(f"/api/candidates/{cid}/").data
        self.assertEqual(detail["resume"]["original_filename"], "rohan_mehta.docx")

    def test_analytics(self):
        self.client.post("/api/applications/", {"job": self.job.id}, format="json")
        self.login(self.rec)
        p = self.client.get("/api/analytics/platform/").data
        self.assertEqual(p["totals"]["active_jobs"], 1)
        self.assertEqual(p["most_demanded_skills"][0]["value"], 1)
        r = self.client.get("/api/analytics/recruiter/").data
        self.assertEqual(r["applications"], 1)
        png = self.client.get("/api/analytics/charts/most-demanded-skills.png")
        self.assertEqual(png.status_code, 200)
        self.assertTrue(png.content.startswith(b"\x89PNG"))
        self.assertEqual(self.client.get("/api/analytics/charts/unknown.png").status_code, 404)
        dash = self.client.get("/api/recruiters/me/dashboard/").data
        self.assertEqual(dash["stats"]["applications_total"], 1)
