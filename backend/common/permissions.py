from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsCandidate(BasePermission):
    message = "Only candidate accounts can perform this action."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == "candidate")


class IsRecruiter(BasePermission):
    message = "Only recruiter or admin accounts can perform this action."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role in ("recruiter", "admin"))


class IsJobOwnerOrReadOnly(BasePermission):
    """Anyone authenticated can read jobs; only the recruiter who posted a job (or an admin) can change it."""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated and request.user.role in ("recruiter", "admin"))

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return request.user.role == "admin" or obj.recruiter.user_id == request.user.id
