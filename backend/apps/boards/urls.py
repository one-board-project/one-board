from django.urls import path

from . import views

urlpatterns = [
    path("", views.BoardsView.as_view(), name="boards"),
]
