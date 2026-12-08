from django.db.models import Avg, Count, Q
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from applications.models import Application
from common.permissions import IsRecruiter
from jobs.models import Job

from .models import RecruiterProfile
from .serializers import RecruiterProfileSerializer


class MyRecruiterProfileView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated, IsRecruiter]
    serializer_class = RecruiterProfileSerializer

    def get_object(self):
        return RecruiterProfile.objects.get(user=self.request.user)


class RecruiterDashboardView(APIView):
    permission_classes = [IsAuthenticated, IsRecruiter]

    def get(self, request):
        profile = RecruiterProfile.objects.get(user=request.user)
        jobs = Job.objects.filter(recruiter=profile).annotate(
            applicants=Count("applications"),
            shortlisted=Count("applications", filter=Q(applications__status="shortlisted")),
            avg_score=Avg("applications__match_score"),
        ).order_by("-created_at")
        apps = Application.objects.filter(job__recruiter=profile)
        recent = apps.select_related("candidate", "job").order_by("-applied_at")[:8]
        return Response({
            "profile": RecruiterProfileSerializer(profile).data,
            "stats": {
                "jobs_total": jobs.count(),
                "jobs_active": jobs.filter(is_active=True).count(),
                "applications_total": apps.count(),
                "applications_by_status": dict(apps.values_list("status").annotate(n=Count("id"))),
                "average_match_score": apps.aggregate(a=Avg("match_score"))["a"],
            },
            "jobs": [{"id": j.id, "title": j.title, "is_active": j.is_active, "applicants": j.applicants,
                      "shortlisted": j.shortlisted, "avg_score": round(j.avg_score, 1) if j.avg_score else None,
                      "created_at": j.created_at} for j in jobs[:20]],
            "recent_applications": [{"id": a.id, "candidate_id": a.candidate_id, "candidate": a.candidate.full_name,
                                     "job_id": a.job_id, "job": a.job.title, "status": a.status,
                                     "match_score": a.match_score, "applied_at": a.applied_at} for a in recent],
        })
