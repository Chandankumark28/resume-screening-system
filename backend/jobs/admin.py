from django.contrib import admin

from .models import Job, JobSkill, Skill


class JobSkillInline(admin.TabularInline):
    model = JobSkill
    extra = 1


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ["title", "company", "category", "location", "is_active", "created_at"]
    list_filter = ["category", "is_active", "employment_type"]
    search_fields = ["title", "company"]
    inlines = [JobSkillInline]


admin.site.register(Skill)
