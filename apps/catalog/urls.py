from django.urls import path

from . import views

app_name = "catalog"
urlpatterns = [
    path("kelola/", views.mine, name="mine"),
    path("kelola/dataset-baru/", views.new_dataset, name="new"),
    path("aset/<str:kode>/", views.detail, name="detail"),
    path("aset/<str:kode>/klasifikasi/", views.change_access, name="change_access"),
]
