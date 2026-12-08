from django.conf import settings
from django.db import models


class CandidateProfile(models.Model):
    class Education(models.TextChoices):
        NONE = "None"
        DIPLOMA = "Diploma"
        BACHELOR = "Bachelor"
        MASTER = "Master"
        PHD = "PhD"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="candidate_profile")
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=30, blank=True)
    location = models.CharField(max_length=120, blank=True)
    headline = models.CharField(max_length=200, blank=True)
    summary = models.TextField(blank=True)
    years_experience = models.DecimalField(max_digits=4, decimal_places=1, default=0)
    education_level = models.CharField(max_length=20, choices=Education.choices, default=Education.NONE)
    # Values below are written by the AI pipeline after a resume is analysed.
    predicted_category = models.CharField(max_length=60, blank=True, db_index=True)
    readiness_score = models.FloatField(null=True, blank=True)
    cluster_name = models.CharField(max_length=120, blank=True)
    skills = models.ManyToManyField("jobs.Skill", through="CandidateSkill", related_name="candidates")
    is_synthetic = models.BooleanField(default=False, help_text="Seeded demo/synthetic record")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "candidate_profiles"
        indexes = [models.Index(fields=["years_experience"], name="idx_cand_experience")]

    def __str__(self):
        return self.full_name

    def skill_names(self):
        return sorted(cs.skill.name for cs in self.candidate_skills.all())

    def latest_resume(self):
        return self.resumes.filter(status="processed").order_by("-uploaded_at").first()

    def to_ai_payload(self):
        resume = self.latest_resume()
        text = resume.extracted_text if resume else f"{self.headline} {self.summary}"
        return {"id": self.id, "text": text or "", "skills": self.skill_names(), "years_experience": float(self.years_experience)}


class CandidateSkill(models.Model):
    class Source(models.TextChoices):
        RESUME = "resume"
        MANUAL = "manual"

    candidate = models.ForeignKey(CandidateProfile, on_delete=models.CASCADE, related_name="candidate_skills")
    skill = models.ForeignKey("jobs.Skill", on_delete=models.CASCADE, related_name="candidate_skills")
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.RESUME)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "candidate_skills"
        constraints = [models.UniqueConstraint(fields=["candidate", "skill"], name="uniq_candidate_skill")]
