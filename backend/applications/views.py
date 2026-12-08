from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from common import ai_client
from common.ai_client import AIServiceError

from .models import Application
from .serializers import ApplicationSerializer, ApplicationStatusSerializer


class ApplicationViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin,
                         mixins.UpdateModelMixin, viewsets.GenericViewSet):
    """
    Candidates: apply (POST), list their history, withdraw.
    Recruiters: list applications to their jobs, update status / notes (PATCH).
    """
    permission_classes = [IsAuthenticated]
    filterset_fields = ["status", "job"]
    search_fields = ["job__title", "candidate__full_name"]
    ordering_fields = ["applied_at", "match_score"]

    def get_queryset(self):
        qs = Application.objects.select_related("job", "candidate").prefetch_related("candidate__candidate_skills__skill")
        user = self.request.user
        if user.role == "candidate":
            return qs.filter(candidate__user=user)
        if user.role == "recruiter":
            return qs.filter(job__recruiter__user=user)
        return qs

    def get_serializer_class(self):
        if self.action in ("update", "partial_update"):
            return ApplicationStatusSerializer
        return ApplicationSerializer

    def perform_create(self, serializer):
        if self.request.user.role != "candidate":
            raise PermissionDenied("Only candidates can apply to jobs.")
        profile = self.request.user.candidate_profile
        job = serializer.validated_data["job"]
        if Application.objects.filter(candidate=profile, job=job).exists():
            raise serializers.ValidationError({"job": "You have already applied to this job."})
        score = None
        try:
            score = ai_client.match(profile.to_ai_payload(), job.to_ai_payload())["match_score"]
        except AIServiceError:
            pass  # the application is still valid; the score can be computed later by ranking
        serializer.save(candidate=profile, resume=profile.latest_resume(), match_score=score)

    def update(self, request, *args, **kwargs):
        if request.user.role not in ("recruiter", "admin"):
            raise PermissionDenied("Only recruiters can change application status.")
        return super().update(request, *args, **kwargs)

    @action(detail=True, methods=["post"])
    def withdraw(self, request, pk=None):
        app = self.get_object()
        if request.user.role != "candidate":
            raise PermissionDenied("Only the candidate can withdraw an application.")
        app.status = Application.Status.WITHDRAWN
        app.save(update_fields=["status", "updated_at"])
        return Response(ApplicationSerializer(app).data, status=status.HTTP_200_OK)
