from django.urls import path

from .views import PredictionListView, RecommendationListView, RefreshRecommendationsView

urlpatterns = [
    path("", RecommendationListView.as_view(), name="recommendations"),
    path("refresh/", RefreshRecommendationsView.as_view(), name="recommendations-refresh"),
    path("predictions/", PredictionListView.as_view(), name="predictions"),
]
