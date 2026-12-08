from django.db import models


class Application(models.Model):
    class Status(models.TextChoices):
        APPLIED = "applied"
        REVIEWING = "reviewing"
        SHORTLISTED = "shortlisted"
        REJECTED = "rejected"
        HIRED = "hired"
        WITHDRAWN = "withdrawn"

    candidate = models.ForeignKey("candidates.CandidateProfile", on_delete=models.CASCADE, related_name="applications")
    job = models.ForeignKey("jobs.Job", on_delete=models.CASCADE, related_name="applications")
    resume = models.ForeignKey("resumes.Resume", on_delete=models.SET_NULL, null=True, blank=True, related_name="applications")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.APPLIED)
    cover_letter = models.TextField(blank=True)
    match_score = models.FloatField(null=True, blank=True)
    recruiter_notes = models.TextField(blank=True)
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "applications"
        ordering = ["-applied_at"]
        constraints = [models.UniqueConstraint(fields=["candidate", "job"], name="uniq_application")]
        indexes = [models.Index(fields=["status"], name="idx_app_status")]
