from django.contrib import admin

from .models import CandidateProfile, CandidateSkill

admin.site.register(CandidateProfile)
admin.site.register(CandidateSkill)
