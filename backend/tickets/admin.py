from django.contrib import admin
from .models import Attachment, CannedResponse, Tag, Ticket, TicketMessage

admin.site.register(Ticket)
admin.site.register(TicketMessage)
admin.site.register(Attachment)
admin.site.register(CannedResponse)
admin.site.register(Tag)
