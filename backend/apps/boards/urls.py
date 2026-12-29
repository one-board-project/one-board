from django.urls import path

from . import views

urlpatterns = [
    path("", views.BoardsView.as_view(), name="boards"),
    path("join/", views.join_board, name="board-join"),
    path("<int:board_id>/end/", views.end_board, name="board-end"),
]
