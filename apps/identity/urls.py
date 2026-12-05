from django.urls import path

from . import views

app_name = "identity"
urlpatterns = [
    path("masuk/", views.LoginView.as_view(), name="login"),
    path("keluar/", views.logout_view, name="logout"),
    path("administrasi/pengguna/", views.users, name="users"),
    path("notifikasi/", views.notifications, name="notifications"),
]
