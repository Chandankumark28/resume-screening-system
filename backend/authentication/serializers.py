from django.contrib.auth import password_validation
from django.db import transaction
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from candidates.models import CandidateProfile
from recruiters.models import RecruiterProfile

from .models import User


class UserSerializer(serializers.ModelSerializer):
    profile_id = serializers.SerializerMethodField()
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "email", "role", "full_name", "profile_id", "created_at"]

    def _profile(self, obj):
        return getattr(obj, "candidate_profile", None) if obj.role == "candidate" else getattr(obj, "recruiter_profile", None)

    def get_profile_id(self, obj):
        p = self._profile(obj)
        return p.id if p else None

    def get_full_name(self, obj):
        p = self._profile(obj)
        return p.full_name if p else obj.get_full_name()


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8, style={"input_type": "password"})
    role = serializers.ChoiceField(choices=[User.Role.CANDIDATE, User.Role.RECRUITER])
    full_name = serializers.CharField(max_length=150)
    company_name = serializers.CharField(max_length=200, required=False, allow_blank=True)

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value.lower()

    def validate(self, attrs):
        if attrs["role"] == User.Role.RECRUITER and not attrs.get("company_name"):
            raise serializers.ValidationError({"company_name": "Company name is required for recruiters."})
        password_validation.validate_password(attrs["password"], User(email=attrs["email"]))
        return attrs

    @transaction.atomic
    def create(self, data):
        user = User.objects.create_user(email=data["email"], password=data["password"], role=data["role"])
        if user.role == User.Role.CANDIDATE:
            CandidateProfile.objects.create(user=user, full_name=data["full_name"])
        else:
            RecruiterProfile.objects.create(user=user, full_name=data["full_name"], company_name=data["company_name"])
        return user

    def to_representation(self, user):
        refresh = RefreshToken.for_user(user)
        return {"user": UserSerializer(user).data, "access": str(refresh.access_token), "refresh": str(refresh)}


class LoginSerializer(TokenObtainPairSerializer):
    """Standard JWT pair + the user's role so the frontend can route correctly."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = UserSerializer(self.user).data
        return data
