from django.conf import settings
from django.utils import timezone
from rest_framework import serializers

from .models import Board


class CourseCodeField(serializers.CharField):
    """Stores "csc315" and "CSC315" as the same course."""

    def to_internal_value(self, data):
        return super().to_internal_value(data).upper()


class NewBoardSerializer(serializers.ModelSerializer):
    course_code = CourseCodeField(max_length=20)

    class Meta:
        model = Board
        fields = ["course_code", "topic"]


class JoinBoardSerializer(serializers.Serializer):
    token = serializers.CharField()

    def validate_token(self, token):
        """Tokens are lowercase, but a link may be typed in capitals."""
        return token.lower()


class BoardSerializer(serializers.ModelSerializer):
    """What active and past boards share. Needs the request as context."""

    people_count = serializers.SerializerMethodField()
    is_creator = serializers.SerializerMethodField()

    def get_people_count(self, board) -> int:
        """Everyone who has joined, including the user."""
        return board.memberships.count()

    def get_is_creator(self, board) -> bool:
        """Whether the signed-in user owns the board."""
        return board.creator_id == self.context["request"].user.id


class ActiveBoardSerializer(BoardSerializer):
    link = serializers.SerializerMethodField()

    class Meta:
        model = Board
        fields = ["id", "course_code", "topic", "people_count", "link", "is_creator"]

    def get_link(self, board) -> str:
        return f"{settings.FRONTEND_URL}/j/{board.token}"


class PastBoardSerializer(BoardSerializer):
    status = serializers.SerializerMethodField()
    date = serializers.SerializerMethodField()

    class Meta:
        model = Board
        fields = ["id", "course_code", "topic", "people_count", "status", "date", "is_creator"]

    def get_status(self, board) -> str:
        """Always "ended" for now. "left" arrives with leaving a board (#39)."""
        return "ended"

    def get_date(self, board) -> str:
        """The day the board ended, in the server's time zone."""
        return timezone.localdate(board.ended_at).isoformat()
