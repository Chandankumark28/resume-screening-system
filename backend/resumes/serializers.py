from pathlib import Path

from django.conf import settings
from rest_framework import serializers

from .models import Resume

ALLOWED = {".pdf", ".docx"}


class ResumeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resume
        fields = ["id", "original_filename", "file_type", "file_size", "status", "education", "experience",
                  "analysis", "error_message", "uploaded_at", "processed_at"]


class ResumeDetailSerializer(ResumeSerializer):
    class Meta(ResumeSerializer.Meta):
        fields = ResumeSerializer.Meta.fields + ["extracted_text", "cleaned_text"]


class ResumeUploadSerializer(serializers.Serializer):
    file = serializers.FileField()

    def validate_file(self, f):
        """First-line validation in Django (extension, size, signature); the AI service validates again."""
        ext = Path(f.name).suffix.lower()
        if ext not in ALLOWED:
            raise serializers.ValidationError("Only PDF and DOCX resumes are accepted.")
        if f.size > settings.MAX_RESUME_SIZE_MB * 1024 * 1024:
            raise serializers.ValidationError(f"File exceeds {settings.MAX_RESUME_SIZE_MB} MB.")
        head = f.read(4)
        f.seek(0)
        if (ext == ".pdf" and head != b"%PDF") or (ext == ".docx" and head != b"PK\x03\x04"):
            raise serializers.ValidationError("File content does not match its extension.")
        return f
