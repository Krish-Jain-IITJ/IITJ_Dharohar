from django.urls import path
from . import views

urlpatterns = [
    path("csrf/", views.csrf),
    path("me/", views.me),
    path("clubs/<slug:slug>/chat/<str:visibility>/", views.messages),
]


