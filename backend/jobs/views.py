from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from applications.models import Application
from candidates.models import CandidateProfile
from common import ai_client
from common.permissions import IsCandidate, IsJobOwnerOrReadOnly, IsRecruiter

from .filters import JobFilter
from .models import Job, Skill
from .serializers import JobSerializer, SkillSerializer


class SkillViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = Skill.objects.all()
    serializer_class = SkillSerializer
    search_fields = ["name"]
    filterset_fields = ["domain"]
    pagination_class = None


class JobViewSet(viewsets.ModelViewSet):
    """CRUD for job postings. Candidates see active jobs; recruiters also see their own inactive jobs."""
    serializer_class = JobSerializer
    permission_classes = [IsAuthenticated, IsJobOwnerOrReadOnly]
    filterset_class = JobFilter
    search_fields = ["title", "description", "company", "category"]
    ordering_fields = ["created_at", "salary_max", "min_experience", "title"]

    def get_queryset(self):
        qs = (Job.objects.select_related("recruiter")
              .prefetch_related("job_skills__skill")
              .annotate(applicant_count=Count("applications", distinct=True)))
        user = self.request.user
        if user.role == "admin":
            return qs
        if user.role == "recruiter":
            return qs.filter(Q(is_active=True) | Q(recruiter__user=user))
        return qs.filter(is_active=True)

    def perform_create(self, serializer):
        if not hasattr(self.request.user, "recruiter_profile"):
            raise PermissionDenied("A recruiter profile is required to post jobs.")
        profile = self.request.user.recruiter_profile
        serializer.save(recruiter=profile, company=serializer.validated_data.get("company") or profile.company_name)

    def _owned_job(self, pk):
        job = get_object_or_404(Job.objects.prefetch_related("job_skills__skill"), pk=pk)
        if self.request.user.role != "admin" and job.recruiter.user_id != self.request.user.id:
            raise PermissionDenied("You can only view applicants for your own jobs.")
        return job

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated, IsRecruiter])
    def applicants(self, request, pk=None):
        from applications.serializers import ApplicationSerializer

        job = self._owned_job(pk)
        apps = job.applications.select_related("candidate", "job").prefetch_related("candidate__candidate_skills__skill")
        status_filter = request.query_params.get("status")
        if status_filter:
            apps = apps.filter(status=status_filter)
        page = self.paginate_queryset(apps.order_by("-match_score"))
        return self.get_paginated_response(ApplicationSerializer(page, many=True).data)

    @action(detail=True, methods=["post"], url_path="rank-candidates", permission_classes=[IsAuthenticated, IsRecruiter])
    def rank_candidates(self, request, pk=None):
        """Rank applicants (scope=applicants, default) or every candidate with skills (scope=all) for this job."""
        job = self._owned_job(pk)
        scope = request.data.get("scope", request.query_params.get("scope", "applicants"))
        if scope == "all":
            candidates = CandidateProfile.objects.filter(candidate_skills__isnull=False).distinct()
        else:
            candidates = CandidateProfile.objects.filter(applications__job=job)
        candidates = list(candidates.prefetch_related("candidate_skills__skill", "resumes")[:2000])
        if not candidates:
            return Response({"job_id": job.id, "count": 0, "ranking": []})
        result = ai_client.rank_candidates(job.to_ai_payload(), [c.to_ai_payload() for c in candidates], top_k=200)
        by_id = {c.id: c for c in candidates}
        for row in result["ranking"]:
            c = by_id[row["candidate_id"]]
            row.update(full_name=c.full_name, years_experience=float(c.years_experience),
                       predicted_category=c.predicted_category, location=c.location)
            Application.objects.filter(job=job, candidate=c).update(match_score=row["match_score"])
        return Response(result)

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated, IsCandidate])
    def match(self, request, pk=None):
        """Match score between the logged-in candidate and this job, plus a skill-gap breakdown."""
        job = self.get_object()
        profile = request.user.candidate_profile
        return Response(ai_client.match(profile.to_ai_payload(), job.to_ai_payload()))
