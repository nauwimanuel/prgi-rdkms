from django.urls import path

from . import api, views

app_name = "access"
urlpatterns = [
    path("aset/<str:kode>/minta-akses/", views.new_request, name="new"),
    path("aset/<str:kode>/unduh/", views.download_link, name="download_link"),
    path("unduh/<str:token>/", views.download, name="download"),
    path("permintaan/saya/", views.mine, name="mine"),
    path("permintaan/masuk/", views.incoming, name="incoming"),
    path("permintaan/<int:pk>/", views.detail, name="detail"),
    path("permintaan/<int:pk>/batal/", views.cancel, name="cancel"),
    # REST API
    path("api/permintaan-akses/", api.create_request, name="api_create"),
    path("api/permintaan-akses/<int:pk>/keputusan/", api.decide_request, name="api_decide"),
    path("api/aset/<str:kode>/tautan-unduh/", api.download_link, name="api_download_link"),
]
