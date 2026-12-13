from django.urls import path
from . import views

urlpatterns = [
    path("clubs/<slug:slug>/admins/", views.club_admin_list),
    path("clubs/<slug:slug>/tickets/", views.tickets),
    path("clubs/<slug:slug>/tickets/stats/", views.stats),
    path("clubs/<slug:slug>/tickets/bulk/", views.bulk),
    path("clubs/<slug:slug>/tickets/canned/", views.canned),
    path("clubs/<slug:slug>/tickets/canned/<int:pk>/", views.canned_delete),
    path("clubs/<slug:slug>/tickets/<int:pk>/", views.ticket_detail),
    path("clubs/<slug:slug>/tickets/<int:pk>/reply/", views.ticket_reply),
    path("clubs/<slug:slug>/tickets/<int:pk>/attachments/<int:att_id>/", views.attachment),
]
