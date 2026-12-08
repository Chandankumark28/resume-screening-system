from django.db import transaction
from rest_framework import serializers

from .models import Job, JobSkill, Skill


def normalise_skills(names):
    return sorted({n.strip().lower() for n in names if n and n.strip()})


def get_or_create_skills(names):
    from ai_service.skill_extraction.skills_db import SKILLS

    skills = []
    for name in normalise_skills(names):
        skill, _ = Skill.objects.get_or_create(name=name, defaults={"domain": SKILLS.get(name, {}).get("domain", "other")})
        skills.append(skill)
    return skills


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ["id", "name", "domain"]


class JobSerializer(serializers.ModelSerializer):
    required_skills = serializers.ListField(child=serializers.CharField(max_length=100), write_only=True, required=False)
    preferred_skills = serializers.ListField(child=serializers.CharField(max_length=100), write_only=True, required=False)
    skills = serializers.SerializerMethodField()
    recruiter_name = serializers.CharField(source="recruiter.full_name", read_only=True)
    applicant_count = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = Job
        fields = ["id", "title", "company", "description", "category", "location", "employment_type",
                  "min_experience", "salary_min", "salary_max", "is_active", "required_skills", "preferred_skills",
                  "skills", "recruiter", "recruiter_name", "applicant_count", "created_at", "updated_at"]
        read_only_fields = ["recruiter", "created_at", "updated_at"]
        extra_kwargs = {"company": {"required": False}}

    def get_skills(self, obj):
        out = {"required": [], "preferred": []}
        for js in obj.job_skills.all():
            out[js.importance].append(js.skill.name)
        return {k: sorted(v) for k, v in out.items()}

    def validate(self, attrs):
        smin, smax = attrs.get("salary_min"), attrs.get("salary_max")
        if smin and smax and smin > smax:
            raise serializers.ValidationError({"salary_max": "salary_max must be greater than salary_min."})
        if self.instance is None and not attrs.get("required_skills"):
            raise serializers.ValidationError({"required_skills": "At least one required skill is needed."})
        return attrs

    def _save_skills(self, job, required, preferred):
        if required is None and preferred is None:
            return
        if required is not None:
            job.job_skills.filter(importance=JobSkill.Importance.REQUIRED).delete()
        if preferred is not None:
            job.job_skills.filter(importance=JobSkill.Importance.PREFERRED).delete()
        required_set = {s.name for s in get_or_create_skills(required or [])}
        for skill in get_or_create_skills(required or []):
            JobSkill.objects.update_or_create(job=job, skill=skill, defaults={"importance": "required"})
        for skill in get_or_create_skills(preferred or []):
            if skill.name not in required_set:
                JobSkill.objects.get_or_create(job=job, skill=skill, defaults={"importance": "preferred"})

    @transaction.atomic
    def create(self, data):
        required, preferred = data.pop("required_skills", []), data.pop("preferred_skills", [])
        job = Job.objects.create(**data)
        self._save_skills(job, required, preferred)
        return job

    @transaction.atomic
    def update(self, job, data):
        required, preferred = data.pop("required_skills", None), data.pop("preferred_skills", None)
        job = super().update(job, data)
        self._save_skills(job, required, preferred)
        return job
