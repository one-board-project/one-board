from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import User


class PrivateUserSerializer(serializers.ModelSerializer):
    """A user's own account details. Never use this for other users."""

    email_verified = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "pseudonym", "full_name", "email", "email_verified"]
        read_only_fields = fields

    def get_email_verified(self, user) -> bool:
        return user.email_verified_at is not None


class PublicUserSerializer(serializers.ModelSerializer):
    """The only user details peers may see (FR-01.4)."""

    class Meta:
        model = User
        fields = ["id", "pseudonym"]
        read_only_fields = fields


class RegisterSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(
        max_length=128,
        trim_whitespace=False,
        write_only=True,
        style={"input_type": "password"},
    )

    def validate_email(self, value):
        return User.clean_email(value)

    def validate(self, attrs):
        candidate = User(email=attrs["email"], full_name=attrs["full_name"])
        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)}) from exc
        return attrs


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(
        max_length=128,
        trim_whitespace=False,
        write_only=True,
        style={"input_type": "password"},
    )

    def validate_email(self, value):
        return User.clean_email(value)


class GoogleAuthSerializer(serializers.Serializer):
    id_token = serializers.CharField(
        max_length=4096,
        trim_whitespace=True,
        write_only=True,
    )


class GitHubAuthSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=255, trim_whitespace=True)
    redirect_uri = serializers.URLField(max_length=500)


class RefreshSerializer(serializers.Serializer):
    refresh = serializers.CharField(max_length=4096, write_only=True)


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField(max_length=4096, write_only=True)


class EmailVerifySerializer(serializers.Serializer):
    token = serializers.CharField(max_length=256, trim_whitespace=True)


class PasswordForgotSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        return User.clean_email(value)


class PasswordResetSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=256, trim_whitespace=True)
    password = serializers.CharField(
        max_length=128,
        trim_whitespace=False,
        write_only=True,
        style={"input_type": "password"},
    )
