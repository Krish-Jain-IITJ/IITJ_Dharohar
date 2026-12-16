from django.urls import path

from . import views

urlpatterns = [
    path("foundx/items/", views.items),
    path("foundx/items/<int:pk>/", views.item_detail),
    path("foundx/items/<int:pk>/image/", views.image),
    path("foundx/items/<int:pk>/claims/", views.claims),
]
