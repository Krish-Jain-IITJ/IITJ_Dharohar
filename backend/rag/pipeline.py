from dataclasses import dataclass
from datetime import datetime, timedelta, timezone 
from email.utils import parsedate_to_datetime

from django.conf import settings
from django.db import IntegrityError , transaction
from . import extract, filters, mailbox, summarize
from .models import ClubMailRule, EmailLog, MailState, Update
from .redact import redact

LOCK_PATH = settings.BASE_DIR/".mail_sync.lock"

