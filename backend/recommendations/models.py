from django.db import models


class JobRecommendation(models.Model):
    candidate = models.ForeignKey("candidates.CandidateProfile", on_delete=models.CASCADE, related_name="recommendations")
    job = models.ForeignKey("jobs.Job", on_delete=models.CASCADE, related_name="recommendations")
    match_score = models.FloatField(db_index=True)
    components = models.JSONField(default=dict)
    matched_skills = models.JSONField(default=list)
    missing_skills = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "job_recommendations"
        ordering = ["-match_score"]
        constraints = [models.UniqueConstraint(fields=["candidate", "job"], name="uniq_recommendation")]


class ModelPrediction(models.Model):
    """Audit trail of every model output stored for a candidate."""
    candidate = models.ForeignKey("candidates.CandidateProfile", on_delete=models.CASCADE, related_name="predictions")
    resume = models.ForeignKey("resumes.Resume", on_delete=models.SET_NULL, null=True, blank=True, related_name="predictions")
    model_name = models.CharField(max_length=60, db_index=True)
    model_version = models.CharField(max_length=60, blank=True)
    prediction = models.JSONField()
    confidence = models.FloatField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "model_predictions"
        ordering = ["-created_at"]
