from django.core.management.base import BaseCommand, CommandError

from rag.locking import LockBusy
from rag.pipeline import run_sync


class Command(BaseCommand):
    help = "One-off catch-up of older emails. Safe to stop and run again: it resumes."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=30,
                            help="How far back to look (default 30).")
        parser.add_argument("--max-summaries", type=int, default=60,
                            help="Most Groq calls per run (default 60).")
        parser.add_argument("--dry-run", action="store_true",
                            help="Only show what would be ingested. No Groq, no writes.")
        parser.add_argument("--retry-failed", action="store_true",
                            help="Try messages that failed before.")

    def handle(self, *args, **o):
        if not 1 <= o["days"] <= 365:
            raise CommandError("--days must be between 1 and 365")
        try:
            s = run_sync(days=o["days"], max_summaries=o["max_summaries"], dry_run=o["dry_run"],
                         retry_failed=o["retry_failed"], out=self.stdout.write)
        except LockBusy:
            raise CommandError("Another sync is running. Try again in a few minutes.")
        self.stdout.write(
            f"examined={s.examined} drafts={s.drafts} skipped={s.skipped} failed={s.failed}"
        )
        if s.quota_stopped:
            self.stdout.write("Stopped early because of the Groq limit. Run the same command again later.")
