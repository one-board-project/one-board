from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from .models import Board
from .permissions import HasVerifiedEmail
from .serializers import ActiveBoardSerializer, NewBoardSerializer, PastBoardSerializer


class BoardsView(APIView):
    def get_permissions(self):
        permissions = super().get_permissions()
        if self.request.method == "POST":
            permissions.append(HasVerifiedEmail())
        return permissions

    def get(self, request):
        """The signed-in user's active board, if any, and their past boards."""
        active = Board.objects.filter(
            memberships__user=request.user, memberships__is_active=True
        ).first()
        past = Board.objects.filter(
            memberships__user=request.user, ended_at__isnull=False
        ).order_by("-ended_at")
        return Response(
            {
                "active_board": ActiveBoardSerializer(active).data if active else None,
                "past_boards": PastBoardSerializer(past, many=True).data,
            }
        )

    def post(self, request):
        new_board = NewBoardSerializer(data=request.data)
        new_board.is_valid(raise_exception=True)
        board = services.create_board(request.user, **new_board.validated_data)
        return Response(ActiveBoardSerializer(board).data, status=status.HTTP_201_CREATED)
