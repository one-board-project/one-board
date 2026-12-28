from rest_framework import serializers

from .models import User


class PrivateUserSerializer(serializers.ModelSerializer):
    """A user's own account details. Never use this for other users."""

    class Meta:
        model = User
        fields = ["id", "pseudonym", "full_name", "email"]
        read_only_fields = fields


class PublicUserSerializer(serializers.ModelSerializer):
    """The only user details peers may see (FR-01.4)."""

    class Meta:
        model = User
        fields = ["id", "pseudonym"]
        read_only_fields = fields
