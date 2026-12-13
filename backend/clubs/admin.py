from django.contrib import admin
from .models import Club, Membership

admin.site.register(Club)


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "club", "role")
    list_filter = ("club", "role")
