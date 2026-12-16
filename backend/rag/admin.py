from django.contrib import admin
from .models import ClubMailRule, EmailLog, MailState, Update


@admin.register(Update)
class UpdateAdmin(admin.ModelAdmin):
    list_display = ("title", "club", "status", "audience", "category", "source_date", "created_at")
    list_filter = ("club", "status", "audience", "category")
    search_fields = ("title", "summary")


@admin.register(ClubMailRule)
class ClubMailRuleAdmin(admin.ModelAdmin):
    list_display = ("club", "enabled", "auto_publish", "default_audience", "min_importance")


@admin.register(MailState)
class MailStateAdmin(admin.ModelAdmin):
    list_display = ("last_uid", "last_run_at", "last_error")


@admin.register(EmailLog)
class EmailLogAdmin(admin.ModelAdmin):
    list_display = ("uid", "status", "reason", "clubs", "processed_at")
    list_filter = ("status",)
