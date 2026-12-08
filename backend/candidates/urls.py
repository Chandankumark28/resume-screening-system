from django.urls import path

from .views import CandidateDetailView, CandidateSearchView, DashboardView, MyProfileView, SkillGapView

urlpatterns = [
    path("me/", MyProfileView.as_view(), name="candidate-me"),
    path("me/dashboard/", DashboardView.as_view(), name="candidate-dashboard"),
    path("me/skill-gap/", SkillGapView.as_view(), name="candidate-skill-gap"),
    path("search/", CandidateSearchView.as_view(), name="candidate-search"),
    path("<int:pk>/", CandidateDetailView.as_view(), name="candidate-detail"),
]
