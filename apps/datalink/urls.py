from django.urls import path

from apps.datalink import views

app_name = "datalink"

urlpatterns = [
    path("", views.datalink_list, name="board"),
    path("new/", views.datalink_create, name="create"),
    path("<uuid:pk>/edit/", views.datalink_edit, name="edit"),
    path("<uuid:pk>/test/", views.datalink_test, name="test"),
    path("<uuid:pk>/credentials/", views.datalink_credentials, name="credentials"),
    path("<uuid:pk>/export/", views.datalink_export, name="export"),
    path("<uuid:pk>/delete/", views.datalink_delete, name="delete"),
]
