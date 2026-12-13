from django.urls import path
from . import views

urlpatterns = [
    path("csrf/", views.csrf),
    path("me/", views.me),
    path("gifs/", views.gifs),
    path("clubs/<slug:slug>/chat/<str:visibility>/upload/", views.upload),
    path("clubs/<slug:slug>/chat/<str:visibility>/file/", views.file),
    path("clubs/<slug:slug>/chat/<str:visibility>/", views.messages),
]


