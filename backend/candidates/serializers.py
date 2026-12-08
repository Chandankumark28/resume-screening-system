from rest_framework import serializers

from jobs.serializers import get_or_create_skills

from .models import CandidateProfile, CandidateSkill


class CandidateProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    skills = serializers.SerializerMethodField()
    manual_skills = serializers.ListField(child=serializers.CharField(max_length=100), write_only=True, required=False)
    latest_resume_id = serializers.SerializerMethodField()

    class Meta:
        model = CandidateProfile
        fields = ["id", "email", "full_name", "phone", "location", "headline", "summary", "years_experience",
                  "education_level", "predicted_category", "readiness_score", "cluster_name", "skills",
                  "manual_skills", "latest_resume_id", "created_at", "updated_at"]
        read_only_fields = ["predicted_category", "readiness_score", "cluster_name", "created_at", "updated_at"]

    def get_skills(self, obj):
        return [{"name": cs.skill.name, "domain": cs.skill.domain, "source": cs.source} for cs in obj.candidate_skills.all()]

    def get_latest_resume_id(self, obj):
        r = obj.latest_resume()
        return r.id if r else None

    def validate_years_experience(self, value):
        if value < 0 or value > 60:
            raise serializers.ValidationError("Years of experience must be between 0 and 60.")
        return value

    def update(self, instance, data):
        manual = data.pop("manual_skills", None)
        instance = super().update(instance, data)
        if manual is not None:
            instance.candidate_skills.filter(source=CandidateSkill.Source.MANUAL).delete()
            for skill in get_or_create_skills(manual):
                CandidateSkill.objects.get_or_create(candidate=instance, skill=skill, defaults={"source": "manual"})
        return instance


class CandidateSearchSerializer(serializers.ModelSerializer):
    skills = serializers.SerializerMethodField()
    matched_skill_count = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = CandidateProfile
        fields = ["id", "full_name", "location", "headline", "years_experience", "education_level",
                  "predicted_category", "readiness_score", "cluster_name", "skills", "matched_skill_count"]

    def get_skills(self, obj):
        return sorted(cs.skill.name for cs in obj.candidate_skills.all())
