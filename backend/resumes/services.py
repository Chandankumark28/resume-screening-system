"""Resume processing workflow: store file -> AI analysis -> persist results in MySQL."""
import logging

from django.db import transaction
from django.utils import timezone

from candidates.models import CandidateSkill
from common import ai_client
from common.ai_client import AIServiceError
from jobs.serializers import get_or_create_skills
from recommendations.models import ModelPrediction

from .models import Resume

logger = logging.getLogger(__name__)


def process_resume(resume: Resume) -> Resume:
    resume.file.open("rb")
    try:
        content = resume.file.read()
    finally:
        resume.file.close()
    try:
        result = ai_client.analyze_resume(resume.original_filename, content)
    except AIServiceError as exc:
        resume.status = Resume.Status.FAILED
        resume.error_message = str(exc.detail)
        resume.save(update_fields=["status", "error_message"])
        raise

    with transaction.atomic():
        resume.extracted_text = result.get("raw_text", "")
        resume.cleaned_text = result.get("cleaned_text", "")
        resume.education = result.get("education", {})
        resume.experience = result.get("experience", {})
        resume.analysis = {k: result.get(k) for k in ("contact", "skills", "skills_by_domain", "num_projects",
                                                       "num_certifications", "word_count", "predictions",
                                                       "recommendations", "extraction")}
        resume.status = Resume.Status.PROCESSED
        resume.processed_at = timezone.now()
        resume.error_message = ""
        resume.save()
        _update_profile(resume, result)
    return resume


def _update_profile(resume: Resume, result: dict):
    profile = resume.candidate
    preds = result.get("predictions", {})
    profile.years_experience = result["experience"]["total_years"]
    profile.education_level = result["education"]["highest_level"]
    if preds.get("category"):
        profile.predicted_category = preds["category"]["category"]
    if preds.get("readiness"):
        profile.readiness_score = preds["readiness"]["readiness_score"]
    if preds.get("cluster"):
        profile.cluster_name = preds["cluster"]["cluster_name"]
    contact = result.get("contact", {})
    if contact.get("phone") and not profile.phone:
        profile.phone = contact["phone"][:30]
    profile.save()

    # Resume-derived skills are replaced on every upload; manually added skills are kept.
    profile.candidate_skills.filter(source=CandidateSkill.Source.RESUME).delete()
    manual = set(profile.candidate_skills.values_list("skill__name", flat=True))
    for skill in get_or_create_skills(result.get("skills", [])):
        if skill.name not in manual:
            CandidateSkill.objects.create(candidate=profile, skill=skill, source=CandidateSkill.Source.RESUME)

    names = {"category": "category_classifier", "readiness": "readiness_regressor", "cluster": "skill_clusters",
             "keras_category": "keras_skill_classifier", "pytorch_seniority": "pytorch_seniority_classifier"}
    for key, model_name in names.items():
        if key in preds:
            ModelPrediction.objects.create(candidate=profile, resume=resume, model_name=model_name, model_version="1.0",
                                           prediction=preds[key], confidence=preds[key].get("confidence"))
