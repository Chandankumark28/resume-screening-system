import uuid
from pathlib import Path

from django.db import models


def resume_upload_path(instance, filename):
    # Random file names: never trust/keep user-supplied names on disk or in S3.
    return f"resumes/{instance.candidate_id}/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"


class Resume(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending"
        PROCESSED = "processed"
        FAILED = "failed"

    candidate = models.ForeignKey("candidates.CandidateProfile", on_delete=models.CASCADE, related_name="resumes")
    file = models.FileField(upload_to=resume_upload_path)
    original_filename = models.CharField(max_length=255)
    file_type = models.CharField(max_length=10)
    file_size = models.PositiveIntegerField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True)
    extracted_text = models.TextField(blank=True)
    cleaned_text = models.TextField(blank=True)
    education = models.JSONField(default=dict, blank=True)
    experience = models.JSONField(default=dict, blank=True)
    analysis = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "resumes"
        ordering = ["-uploaded_at"]

    def __str__(self):
        return f"{self.original_filename} ({self.status})"
