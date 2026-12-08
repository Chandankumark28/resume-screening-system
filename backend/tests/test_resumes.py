from django.core.files.uploadedfile import SimpleUploadedFile

from candidates.models import CandidateProfile
from recommendations.models import JobRecommendation, ModelPrediction
from resumes.models import Resume

from .base import BaseAPITest


class ResumeUploadTests(BaseAPITest):
    def setUp(self):
        self.rec = self.make_recruiter()
        self.ml_job = self.make_job(self.rec, title="Machine Learning Engineer", required=("python", "tensorflow", "pytorch", "nlp"),
                                    category="Machine Learning Engineer", min_exp=2)
        self.fe_job = self.make_job(self.rec, title="Frontend Developer", required=("react", "css", "html", "typescript"),
                                    category="Frontend Developer", min_exp=1)
        self.cand = self.make_candidate()
        self.login(self.cand)

    def test_pdf_upload_extracts_and_stores_analysis(self):
        res = self.upload("ananya_iyer.pdf")
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(res.data["status"], "processed")
        resume = Resume.objects.get(id=res.data["id"])
        self.assertIn("tensorflow", resume.analysis["skills"])
        self.assertEqual(resume.education["highest_level"], "Master")
        profile = CandidateProfile.objects.get(user=self.cand)
        self.assertEqual(profile.predicted_category, "Machine Learning Engineer")
        self.assertGreater(profile.candidate_skills.count(), 5)
        self.assertTrue(ModelPrediction.objects.filter(candidate=profile, model_name="category_classifier").exists())
        recs = list(JobRecommendation.objects.filter(candidate=profile).order_by("-match_score"))
        self.assertEqual(recs[0].job_id, self.ml_job.id)  # ML resume should rank the ML job first
        self.assertGreater(recs[0].match_score, recs[-1].match_score)

    def test_docx_upload(self):
        res = self.upload("rohan_mehta.docx")
        self.assertEqual(res.status_code, 201, res.content)
        self.assertIn("django", res.data["analysis"]["skills"])

    def test_rejects_wrong_extension(self):
        res = self.upload("not_a_resume.txt")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(Resume.objects.count(), 0)

    def test_rejects_spoofed_pdf(self):
        fake = SimpleUploadedFile("evil.pdf", b"MZ\x90\x00 this is not a pdf", content_type="application/pdf")
        res = self.client.post("/api/resumes/", {"file": fake}, format="multipart")
        self.assertEqual(res.status_code, 400)

    def test_rejects_oversized_file(self):
        big = SimpleUploadedFile("big.pdf", b"%PDF" + b"0" * (6 * 1024 * 1024), content_type="application/pdf")
        res = self.client.post("/api/resumes/", {"file": big}, format="multipart")
        self.assertEqual(res.status_code, 400)

    def test_corrupt_pdf_marked_failed(self):
        broken = SimpleUploadedFile("broken.pdf", b"%PDF-1.4 garbage without structure", content_type="application/pdf")
        res = self.client.post("/api/resumes/", {"file": broken}, format="multipart")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(Resume.objects.get().status, "failed")

    def test_candidates_only_see_their_own_resumes(self):
        own = self.upload("sofia_garcia.pdf").data["id"]
        self.login(self.make_candidate(email="other@test.local"))
        self.assertEqual(self.client.get(f"/api/resumes/{own}/").status_code, 404)
        self.assertEqual(self.client.get("/api/resumes/").data["count"], 0)

    def test_recruiter_cannot_upload(self):
        self.login(self.rec)
        self.assertEqual(self.upload("ananya_iyer.pdf").status_code, 403)
