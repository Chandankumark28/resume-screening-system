from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from common.permissions import IsCandidate

from .models import JobRecommendation, ModelPrediction
from .serializers import JobRecommendationSerializer, ModelPredictionSerializer
from .services import refresh_recommendations


class RecommendationListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsCandidate]
    serializer_class = JobRecommendationSerializer
    ordering_fields = ["match_score", "created_at"]
    filterset_fields = ["job__category"]

    def get_queryset(self):
        qs = JobRecommendation.objects.filter(candidate__user=self.request.user, job__is_active=True)
        min_score = self.request.query_params.get("min_score")
        if min_score:
            qs = qs.filter(match_score__gte=float(min_score))
        return qs.select_related("job", "job__recruiter").prefetch_related("job__job_skills__skill").order_by("-match_score")


class RefreshRecommendationsView(APIView):
    permission_classes = [IsAuthenticated, IsCandidate]

    def post(self, request):
        count = refresh_recommendations(request.user.candidate_profile)
        return Response({"generated": count})


class PredictionListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsCandidate]
    serializer_class = ModelPredictionSerializer
    filterset_fields = ["model_name"]

    def get_queryset(self):
        return ModelPrediction.objects.filter(candidate__user=self.request.user)
