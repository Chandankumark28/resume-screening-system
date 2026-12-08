from django.conf import settings
from django.db import models


class RecruiterProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="recruiter_profile")
    full_name = models.CharField(max_length=150)
    company_name = models.CharField(max_length=200)
    company_website = models.URLField(blank=True)
    designation = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "recruiter_profiles"

    def __str__(self):
        return f"{self.full_name} ({self.company_name})"
