from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from .models import Board
from .serializers import (
    ActiveBoardSerializer,
    JoinBoardSerializer,
    NewBoardSerializer,
    PastBoardSerializer,
)


class BoardsView(APIView):
    def get(self, request):
        """The signed-in user's active board, if any, and their past boards."""
        active = Board.objects.filter(
            memberships__user=request.user, memberships__is_active=True
        ).first()
        past = (
            Board.objects.filter(memberships__user=request.user, ended_at__isnull=False)
            .order_by("-ended_at")
            .prefetch_related("memberships")  # Counts the people on every board in one query.
        )
        context = {"request": request}
        return Response(
            {
                "active_board": (
                    ActiveBoardSerializer(active, context=context).data if active else None
                ),
                "past_boards": PastBoardSerializer(past, many=True, context=context).data,
            }
        )

    def post(self, request):
        new_board = NewBoardSerializer(data=request.data)
        new_board.is_valid(raise_exception=True)
        board = services.create_board(request.user, **new_board.validated_data)
        return Response(
            ActiveBoardSerializer(board, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


@api_view(["POST"])
def join_board(request):
    link = JoinBoardSerializer(data=request.data)
    link.is_valid(raise_exception=True)
    board = services.join_board(request.user, link.validated_data["token"])
    return Response(ActiveBoardSerializer(board, context={"request": request}).data)


@api_view(["POST"])
def end_board(request, board_id):
    # To anyone who has not joined, the board does not exist.
    board = get_object_or_404(Board, pk=board_id, memberships__user=request.user)
    if board.creator_id != request.user.id:
        raise PermissionDenied("Only the creator can end this board.")
    board.end()
    return Response(PastBoardSerializer(board, context={"request": request}).data)
