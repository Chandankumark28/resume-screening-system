from django.db import transaction

from common import ai_client
from jobs.models import Job

from .models import JobRecommendation


def refresh_recommendations(profile, top_k: int = 20) -> int:
    """Re-score every active job for the candidate and store the top_k matches."""
    jobs = list(Job.objects.filter(is_active=True).prefetch_related("job_skills__skill"))
    payload = profile.to_ai_payload()
    if not jobs or not payload["skills"]:
        JobRecommendation.objects.filter(candidate=profile).delete()
        return 0
    result = ai_client.recommend(payload, [j.to_ai_payload() for j in jobs], top_k=top_k)
    with transaction.atomic():
        JobRecommendation.objects.filter(candidate=profile).delete()
        JobRecommendation.objects.bulk_create([
            JobRecommendation(candidate=profile, job_id=r["job_id"], match_score=r["match_score"],
                              components=r["components"], matched_skills=r["matched_skills"],
                              missing_skills=r["missing_skills"])
            for r in result["recommendations"]
        ])
    return len(result["recommendations"])
