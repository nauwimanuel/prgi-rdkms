from django.urls import path

from . import views

app_name = "curation"
urlpatterns = [
    path("kurasi/", views.queue, name="queue"),
    path("kurasi/<str:kode>/", views.review, name="review"),
]
