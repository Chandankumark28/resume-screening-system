from rest_framework import serializers

from .models import RecruiterProfile


class RecruiterProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = RecruiterProfile
        fields = ["id", "email", "full_name", "company_name", "company_website", "designation", "phone", "created_at"]
        read_only_fields = ["created_at"]
