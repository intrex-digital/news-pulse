from django.urls import path

from apps.tickers import views

app_name = "tickers"

urlpatterns = [
    path("", views.ticker_board, name="board"),
    path("new/", views.ticker_create, name="create"),
    path("<uuid:pk>/edit/", views.ticker_edit, name="edit"),
    path("<uuid:pk>/<str:action>/", views.ticker_transition, name="transition"),
]
