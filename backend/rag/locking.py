"""A lock file so two sync runs (cron + a manual backfill) never overlap."""
import os
import time
from contextlib import contextmanager


class LockBusy(Exception):
    pass


@contextmanager
def sync_lock(path, stale_seconds=1800):
    path = str(path)
    for attempt in (1, 2):
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            too_old = time.time() - os.path.getmtime(path) > stale_seconds
            if attempt == 2 or not too_old:
                raise LockBusy("Another sync is already running")
            os.remove(path)               # left behind by a crashed run
    try:
        os.write(fd, str(os.getpid()).encode())
        yield
    finally:
        os.close(fd)
        try:
            os.remove(path)
        except OSError:
            pass
