from django.urls import path

from .views import ChartView, PlatformAnalyticsView, RecruiterAnalyticsView

urlpatterns = [
    path("platform/", PlatformAnalyticsView.as_view(), name="analytics-platform"),
    path("recruiter/", RecruiterAnalyticsView.as_view(), name="analytics-recruiter"),
    path("charts/<slug:name>.png", ChartView.as_view(), name="analytics-chart"),
]
