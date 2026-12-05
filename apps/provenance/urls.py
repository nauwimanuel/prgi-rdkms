from django.urls import path

from . import views

app_name = "provenance"
urlpatterns = [path("aset/<str:kode>/asal-usul/", views.history, name="history")]
