from collections import Counter

from django.db.models import Avg, Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from applications.models import Application
from common.permissions import IsCandidate, IsRecruiter
from jobs.models import Job, JobSkill
from recommendations.models import JobRecommendation, ModelPrediction
from resumes.serializers import ResumeSerializer

from .models import CandidateProfile
from .serializers import CandidateProfileSerializer, CandidateSearchSerializer


class MyProfileView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated, IsCandidate]
    serializer_class = CandidateProfileSerializer

    def get_object(self):
        return CandidateProfile.objects.prefetch_related("candidate_skills__skill").get(user=self.request.user)


class DashboardView(APIView):
    permission_classes = [IsAuthenticated, IsCandidate]

    def get(self, request):
        profile = request.user.candidate_profile
        apps = Application.objects.filter(candidate=profile)
        recs = JobRecommendation.objects.filter(candidate=profile).select_related("job")[:5]
        resume = profile.latest_resume()
        return Response({
            "profile": CandidateProfileSerializer(profile).data,
            "stats": {
                "applications": apps.count(),
                "applications_by_status": dict(apps.values_list("status").annotate(n=Count("id"))),
                "recommendations": JobRecommendation.objects.filter(candidate=profile).count(),
                "average_recommendation_score": JobRecommendation.objects.filter(candidate=profile).aggregate(a=Avg("match_score"))["a"],
                "skills": profile.candidate_skills.count(),
                "resumes": profile.resumes.count(),
            },
            "top_recommendations": [{"job_id": r.job_id, "title": r.job.title, "company": r.job.company,
                                     "match_score": r.match_score} for r in recs],
            "latest_resume": ResumeSerializer(resume).data if resume else None,
        })


class SkillGapView(APIView):
    """Skill gap vs. one job (?job_id=) or vs. market demand for the candidate's predicted category."""
    permission_classes = [IsAuthenticated, IsCandidate]

    def get(self, request):
        profile = request.user.candidate_profile
        have = set(profile.skill_names())
        job_id = request.query_params.get("job_id")
        if job_id:
            job = get_object_or_404(Job, pk=job_id, is_active=True)
            target = {js.skill.name: js.importance for js in job.job_skills.select_related("skill")}
            required = {s for s, imp in target.items() if imp == "required"}
            return Response({
                "mode": "job", "job": {"id": job.id, "title": job.title, "company": job.company},
                "have": sorted(have & set(target)), "missing_required": sorted(required - have),
                "missing_preferred": sorted(set(target) - required - have),
                "coverage_percent": round(100 * len(have & required) / len(required), 1) if required else 0,
            })
        category = request.query_params.get("category") or profile.predicted_category
        jobs = Job.objects.filter(is_active=True)
        if category:
            jobs = jobs.filter(category=category)
        demand = Counter(JobSkill.objects.filter(job__in=jobs, importance="required").values_list("skill__name", flat=True))
        total_jobs = jobs.count() or 1
        market = [{"skill": s, "demand_percent": round(100 * n / total_jobs, 1), "have": s in have}
                  for s, n in demand.most_common(20)]
        top = [m for m in market if m["demand_percent"] >= 15] or market[:10]
        covered = sum(1 for m in top if m["have"])
        return Response({
            "mode": "market", "category": category or "All categories", "jobs_analysed": jobs.count(),
            "skills": market, "missing_high_demand": [m["skill"] for m in top if not m["have"]],
            "coverage_percent": round(100 * covered / len(top), 1) if top else 0,
        })


class CandidateSearchView(generics.ListAPIView):
    """Recruiter search: ?skills=python,django&min_experience=2&category=...&education=Master&q=name"""
    permission_classes = [IsAuthenticated, IsRecruiter]
    serializer_class = CandidateSearchSerializer
    filter_backends = []

    def get_queryset(self):
        p = self.request.query_params
        qs = CandidateProfile.objects.prefetch_related("candidate_skills__skill")
        skills = [s.strip().lower() for s in p.get("skills", "").split(",") if s.strip()]
        if skills:
            qs = qs.filter(candidate_skills__skill__name__in=skills).annotate(
                matched_skill_count=Count("candidate_skills", filter=Q(candidate_skills__skill__name__in=skills), distinct=True)
            ).order_by("-matched_skill_count", "-years_experience")
            if p.get("match") == "all":
                qs = qs.filter(matched_skill_count=len(skills))
        else:
            qs = qs.order_by("-readiness_score", "-years_experience")
        if p.get("min_experience"):
            qs = qs.filter(years_experience__gte=p["min_experience"])
        if p.get("category"):
            qs = qs.filter(predicted_category=p["category"])
        if p.get("education"):
            qs = qs.filter(education_level=p["education"])
        if p.get("q"):
            qs = qs.filter(Q(full_name__icontains=p["q"]) | Q(headline__icontains=p["q"]))
        return qs.distinct()


class CandidateDetailView(APIView):
    """Recruiter view of a candidate: profile, latest resume analysis and stored model predictions."""
    permission_classes = [IsAuthenticated, IsRecruiter]

    def get(self, request, pk):
        profile = get_object_or_404(CandidateProfile.objects.prefetch_related("candidate_skills__skill"), pk=pk)
        resume = profile.latest_resume()
        predictions = ModelPrediction.objects.filter(candidate=profile)[:10]
        return Response({
            "profile": CandidateSearchSerializer(profile).data,
            "contact": {"email": profile.user.email, "phone": profile.phone},
            "resume": ResumeSerializer(resume).data if resume else None,
            "predictions": [{"model": m.model_name, "prediction": m.prediction, "confidence": m.confidence,
                             "created_at": m.created_at} for m in predictions],
            "applications_to_my_jobs": list(Application.objects.filter(candidate=profile, job__recruiter__user=request.user)
                                            .values("id", "job_id", "job__title", "status", "match_score")),
        })
