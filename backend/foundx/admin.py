from django.contrib import admin

from .models import Claim, Item


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "status", "source_date", "created_at")
    list_filter = ("kind", "status")
    search_fields = ("title", "description")


@admin.register(Claim)
class ClaimAdmin(admin.ModelAdmin):
    list_display = ("item", "kind", "user", "contact", "note", "created_at")
    list_filter = ("kind",)

    @admin.display(description="email")
    def contact(self, obj):          # only staff see this; the public list never shows emails
        return obj.user.email
