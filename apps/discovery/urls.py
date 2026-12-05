from django.urls import path

from . import api, views

app_name = "discovery"
urlpatterns = [
    path("jelajah/", views.search, name="search"),
    path("api/aset/", api.asset_list, name="api_list"),
    path("api/aset/<str:kode>/", api.asset_detail, name="api_detail"),
]
