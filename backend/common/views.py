from django.conf import settings
from django.http import Http404, HttpResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from common import ai_client


@api_view(["GET"])
@permission_classes([AllowAny])
def api_root(request):
    return Response({
        "auth": "/api/auth/", "candidates": "/api/candidates/", "recruiters": "/api/recruiters/",
        "jobs": "/api/jobs/", "resumes": "/api/resumes/", "applications": "/api/applications/",
        "recommendations": "/api/recommendations/", "analytics": "/api/analytics/",
        "ai_service_docs": settings.AI_SERVICE_URL + "/docs",
    })


@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    from django.db import connection

    with connection.cursor() as cur:
        cur.execute("SELECT 1")
    return Response({"status": "ok", "database": connection.vendor, "ai_service": ai_client.health()})


def frontend_page(request, page):
    path = settings.FRONTEND_DIR / f"{page}.html"
    if not path.exists():
        raise Http404("Page not found")
    return HttpResponse(path.read_text(encoding="utf-8"), content_type="text/html")
