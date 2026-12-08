from rest_framework import serializers

from jobs.models import Job

from .models import Application


class ApplicationSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source="job.title", read_only=True)
    company = serializers.CharField(source="job.company", read_only=True)
    candidate_name = serializers.CharField(source="candidate.full_name", read_only=True)
    candidate_skills = serializers.SerializerMethodField()
    job = serializers.PrimaryKeyRelatedField(queryset=Job.objects.filter(is_active=True))

    class Meta:
        model = Application
        fields = ["id", "job", "job_title", "company", "candidate", "candidate_name", "candidate_skills", "resume",
                  "status", "cover_letter", "match_score", "recruiter_notes", "applied_at", "updated_at"]
        read_only_fields = ["candidate", "resume", "status", "match_score", "recruiter_notes", "applied_at", "updated_at"]

    def get_candidate_skills(self, obj):
        return sorted(cs.skill.name for cs in obj.candidate.candidate_skills.all())


class ApplicationStatusSerializer(serializers.ModelSerializer):
    """Recruiters may only change the status and their private notes."""

    class Meta:
        model = Application
        fields = ["id", "status", "recruiter_notes"]

    def validate_status(self, value):
        if value == Application.Status.WITHDRAWN:
            raise serializers.ValidationError("Only the candidate can withdraw an application.")
        return value
