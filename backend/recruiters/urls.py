from django.urls import path

from .views import MyRecruiterProfileView, RecruiterDashboardView

urlpatterns = [
    path("me/", MyRecruiterProfileView.as_view(), name="recruiter-me"),
    path("me/dashboard/", RecruiterDashboardView.as_view(), name="recruiter-dashboard"),
]
