from django.urls import path
from . import views

urlpatterns = [
    path("clubs/<slug:slug>/updates/", views.updates),
    path("clubs/<slug:slug>/updates/<int:pk>/", views.update_detail),
]
