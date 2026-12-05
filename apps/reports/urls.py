from django.urls import path

from . import views

app_name = "reports"
urlpatterns = [
    path("", views.beranda, name="beranda"),
    path("ringkasan/", views.summary, name="summary"),
]
