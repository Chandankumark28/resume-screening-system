from django.http import Http404, HttpResponse
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from common.permissions import IsRecruiter

from . import charts, services


class PlatformAnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(services.platform_stats())


class RecruiterAnalyticsView(APIView):
    permission_classes = [IsAuthenticated, IsRecruiter]

    def get(self, request):
        return Response(services.recruiter_stats(request.user))


class ChartView(APIView):
    """PNG chart, e.g. /api/analytics/charts/most-demanded-skills.png"""
    permission_classes = [IsAuthenticated]

    def get(self, request, name):
        if name not in charts.CHARTS:
            raise Http404("Unknown chart")
        return HttpResponse(charts.render(name, services.platform_stats()), content_type="image/png")
