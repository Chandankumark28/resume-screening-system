from rest_framework import serializers

from jobs.serializers import JobSerializer

from .models import JobRecommendation, ModelPrediction


class JobRecommendationSerializer(serializers.ModelSerializer):
    job = JobSerializer(read_only=True)

    class Meta:
        model = JobRecommendation
        fields = ["id", "job", "match_score", "components", "matched_skills", "missing_skills", "created_at"]


class ModelPredictionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ModelPrediction
        fields = ["id", "model_name", "model_version", "prediction", "confidence", "resume", "created_at"]
