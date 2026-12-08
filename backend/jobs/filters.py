import django_filters

from .models import Job


class JobFilter(django_filters.FilterSet):
    min_experience_max = django_filters.NumberFilter(field_name="min_experience", lookup_expr="lte")
    salary_at_least = django_filters.NumberFilter(field_name="salary_max", lookup_expr="gte")
    skill = django_filters.CharFilter(method="filter_skill")
    location = django_filters.CharFilter(lookup_expr="icontains")
    mine = django_filters.BooleanFilter(method="filter_mine")

    class Meta:
        model = Job
        fields = ["category", "employment_type", "is_active", "location"]

    def filter_skill(self, qs, name, value):
        for s in [v.strip().lower() for v in value.split(",") if v.strip()]:
            qs = qs.filter(job_skills__skill__name=s)
        return qs.distinct()

    def filter_mine(self, qs, name, value):
        user = self.request.user
        if value and user.is_authenticated and hasattr(user, "recruiter_profile"):
            return qs.filter(recruiter=user.recruiter_profile)
        return qs
