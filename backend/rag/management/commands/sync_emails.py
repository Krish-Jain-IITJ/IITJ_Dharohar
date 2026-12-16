import time

from django.core.management.base import BaseCommand

from rag.locking import LockBusy
from rag.pipeline import run_sync


class Command(BaseCommand):
    help = "Fetch NEW emails since the last run and create draft updates."

    def add_arguments(self, parser):
        parser.add_argument("--max-summaries", type=int, default=30,
                            help="Most Groq calls per run (protects the free quota).")
        parser.add_argument("--dry-run", action="store_true",
                            help="Only show what would be ingested. No Groq, no writes.")
        parser.add_argument("--loop", type=int, default=0, metavar="SECONDS",
                            help="Keep running, sleeping this long between runs.")

    def once(self, options):
        try:
            s = run_sync(max_summaries=options["max_summaries"], dry_run=options["dry_run"],
                         out=self.stdout.write)
        except LockBusy:
            self.stdout.write("Another sync is running - skipping this one.")
            return
        self.stdout.write(
            f"examined={s.examined} drafts={s.drafts} skipped={s.skipped} "
            f"failed={s.failed} quota_stopped={s.quota_stopped}"
        )

    def handle(self, *args, **options):
        if not options["loop"]:
            self.once(options)
            return
        while True:
            try:
                self.once(options)
            except Exception as exc:                  # keep the loop alive, show the error
                self.stderr.write(f"Sync failed: {exc.__class__.__name__}: {exc}")
            time.sleep(options["loop"])
