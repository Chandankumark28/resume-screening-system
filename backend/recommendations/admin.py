from django.contrib import admin

from .models import JobRecommendation, ModelPrediction

admin.site.register(JobRecommendation)
admin.site.register(ModelPrediction)
