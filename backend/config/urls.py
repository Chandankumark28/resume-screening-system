"""Root URL configuration: REST API under /api/, single-page frontend under /."""
from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

from common.views import api_root, frontend_page, health

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", api_root, name="api-root"),
    path("api/health/", health, name="health"),
    path("api/auth/", include("authentication.urls")),
    path("api/candidates/", include("candidates.urls")),
    path("api/recruiters/", include("recruiters.urls")),
    path("api/jobs/", include("jobs.urls")),
    path("api/resumes/", include("resumes.urls")),
    path("api/applications/", include("applications.urls")),
    path("api/recommendations/", include("recommendations.urls")),
    path("api/analytics/", include("analytics.urls")),
    # Frontend static assets and pages (served by Django for simplicity; use nginx/S3+CloudFront in production).
    re_path(r"^(?P<path>(css|js|img)/.*)$", serve, {"document_root": settings.FRONTEND_DIR}),
    path("", frontend_page, {"page": "index"}, name="home"),
    re_path(r"^(?P<page>[a-z\-]+)\.html$", frontend_page, name="page"),
]
