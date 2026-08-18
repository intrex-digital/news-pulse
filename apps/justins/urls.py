from django.urls import path

from apps.justins import views

app_name = "justins"

urlpatterns = [
    path("", views.justin_board, name="board"),
    path("new/", views.justin_create, name="create"),
    path("<uuid:pk>/edit/", views.justin_edit, name="edit"),
    path("<uuid:pk>/<str:action>/", views.justin_transition, name="transition"),
]
