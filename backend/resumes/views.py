import logging
from pathlib import Path

from rest_framework import mixins, status, viewsets
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from common.ai_client import AIServiceError
from common.permissions import IsCandidate
from recommendations.services import refresh_recommendations

from .models import Resume
from .serializers import ResumeDetailSerializer, ResumeSerializer, ResumeUploadSerializer
from .services import process_resume

logger = logging.getLogger(__name__)


class ResumeViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    """Candidates upload and manage their own resumes. POST (multipart, field 'file') uploads + analyses."""
    permission_classes = [IsAuthenticated, IsCandidate]
    parser_classes = [MultiPartParser, FormParser]
    filterset_fields = ["status"]

    def get_queryset(self):
        return Resume.objects.filter(candidate__user=self.request.user)

    def get_serializer_class(self):
        return ResumeDetailSerializer if self.action == "retrieve" else ResumeSerializer

    def create(self, request):
        upload = ResumeUploadSerializer(data=request.data)
        upload.is_valid(raise_exception=True)
        f = upload.validated_data["file"]
        resume = Resume.objects.create(candidate=request.user.candidate_profile, file=f, original_filename=Path(f.name).name[:255],
                                       file_type=Path(f.name).suffix.lower().lstrip("."), file_size=f.size)
        try:
            process_resume(resume)
        except AIServiceError as exc:
            return Response({"error": "resume_processing_failed", "detail": exc.detail,
                             "resume": ResumeSerializer(resume).data}, status=exc.status_code)
        recommendations = 0
        try:
            recommendations = refresh_recommendations(resume.candidate)
        except AIServiceError as exc:  # analysis succeeded; recommendations can be refreshed later
            logger.warning("Recommendation refresh failed: %s", exc)
        data = ResumeDetailSerializer(resume).data
        data["recommendations_generated"] = recommendations
        return Response(data, status=status.HTTP_201_CREATED)

    def perform_destroy(self, instance):
        instance.file.delete(save=False)
        instance.delete()
