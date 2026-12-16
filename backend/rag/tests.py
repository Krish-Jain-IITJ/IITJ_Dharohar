from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.test import APITestCase

from clubs.models import Club, Membership
from rag.models import Update

U = get_user_model()
BASE = "/api/clubs/robotics/updates/"


class UpdateTests(APITestCase):
    def setUp(self):
        self.rob = Club.objects.create(slug="robotics", name="Robotics")
        self.ted = Club.objects.create(slug="tedx", name="TEDx")
        mk = lambda n: U.objects.create_user(n, password="x")
        self.alice, self.carl, self.dana, self.erin = map(mk, ["alice", "carl", "dana", "erin"])
        Membership.objects.create(user=self.alice, club=self.rob, role="admin")
        Membership.objects.create(user=self.carl, club=self.rob)
        Membership.objects.create(user=self.dana, club=self.ted, role="admin")

    def make(self, **kw):
        d = dict(club=self.rob, title="T", summary="Some summary", status="published")
        d.update(kw)
        return Update.objects.create(**d)

    def titles(self, url=BASE):
        return [u["title"] for u in self.client.get(url).data["results"]]

    def test_visibility(self):
        self.make(title="pub")
        self.make(title="mem", audience="members")
        self.make(title="draft", status="draft")
        self.make(title="rej", status="rejected")
        self.make(title="other club", club=self.ted)
        self.make(title="old", expires_at=timezone.now() - timedelta(days=1))
        self.assertEqual(self.titles(), ["pub"])                      # anonymous
        self.client.force_authenticate(self.erin)
        self.assertEqual(self.titles(), ["pub"])                      # logged in, not a member
        self.client.force_authenticate(self.carl)
        self.assertEqual(sorted(self.titles()), ["mem", "pub"])       # member
        self.client.force_authenticate(self.alice)
        self.assertEqual(sorted(self.titles()), ["mem", "pub"])
        r = self.client.get(BASE + "?status=draft").data
        self.assertEqual([u["title"] for u in r["results"]], ["draft"])
        self.assertEqual(r["draft_count"], 1)
        self.assertEqual(len(self.client.get(BASE + "?status=all").data["results"]), 5)
        self.assertEqual(len(self.client.get(BASE + "?include_expired=1").data["results"]), 3)

    def test_non_admin_cannot_see_drafts(self):
        self.make(title="draft", status="draft")
        for who in (None, self.erin, self.carl, self.dana):
            self.client.force_authenticate(who)
            self.assertEqual(self.client.get(BASE + "?status=draft").status_code, 403)
            self.assertEqual(self.client.get(BASE + "?status=all").status_code, 403)

    def test_create_rules(self):
        body = {"title": "Recruitment open", "summary": "Join us this month", "category": "recruitment",
                "deadline_at": "2026-12-31T18:00", "venue": "LHC"}
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post(BASE, body, format="json").status_code, 403)
        for who in (self.carl, self.erin, self.dana):
            self.client.force_authenticate(who)
            self.assertEqual(self.client.post(BASE, body, format="json").status_code, 403)
        self.client.force_authenticate(self.alice)
        r = self.client.post(BASE, body, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["status"], "published")
        self.assertIsNotNone(r.data["published_at"])
        self.assertTrue(r.data["deadline_at"].endswith("+05:30") or "T12:30" in r.data["deadline_at"])
        self.assertIsNotNone(r.data["expires_at"])            # derived from the deadline
        for bad in ({"title": "x"}, {"summary": "no"}, {"category": "nope"},
                    {"deadline_at": "garbage"}, {"deadline_at": "2026-13-45T10:00"}):
            self.assertEqual(self.client.post(BASE, {**body, **bad}, format="json").status_code, 400, bad)

    def test_edit_publish_pin_delete(self):
        u = self.make(title="draft", status="draft")
        url = f"{BASE}{u.id}/"
        self.client.force_authenticate(self.dana)                       # other club's admin
        self.assertEqual(self.client.patch(url, {"status": "published"}, format="json").status_code, 403)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.client.force_authenticate(self.carl)
        self.assertEqual(self.client.patch(url, {"status": "published"}, format="json").status_code, 403)
        self.client.force_authenticate(self.alice)
        r = self.client.patch(url, {"status": "published", "pinned": True, "title": "Edited"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertTrue(r.data["pinned"]); self.assertIsNotNone(r.data["published_at"])
        self.make(title="newer")
        self.assertEqual(self.titles()[0], "Edited")                     # pinned first
        r = self.client.patch(url, {"event_at": "2026-12-20T10:00"}, format="json")
        first = r.data["expires_at"]
        r = self.client.patch(url, {"event_at": "2027-01-20T10:00"}, format="json")
        self.assertNotEqual(first, r.data["expires_at"])                 # recomputed
        self.assertEqual(self.client.patch(url, {"status": "bogus"}, format="json").status_code, 400)
        self.assertEqual(self.client.delete(url).status_code, 204)
        # an admin cannot reach another club's update through their own club URL
        t = self.make(title="ted", club=self.ted)
        self.assertEqual(self.client.patch(f"{BASE}{t.id}/", {"title": "hack"}, format="json").status_code, 404)

    def test_same_email_cannot_create_two_updates(self):
        self.make(source_message_id="<a@b>")
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make(source_message_id="<a@b>")
        self.make(source_message_id="<a@b>", club=self.ted)      # other club is fine
        self.make(); self.make()                                  # blank ids never clash


class WindowTests(APITestCase):
    """days=30 mode: everything from the last month, newest first, expiry ignored."""

    def setUp(self):
        self.rob = Club.objects.create(slug="robotics", name="Robotics")
        self.url = "/api/clubs/robotics/updates/"

    def make(self, title, days_ago, **kw):
        when = timezone.now() - timedelta(days=days_ago)
        return Update.objects.create(club=self.rob, title=title, summary="Some summary",
                                     status="published", source_date=when, **kw)

    def test_month_window_newest_first_ignores_expiry(self):
        self.make("recent", 2)
        self.make("older", 20, expires_at=timezone.now() - timedelta(days=5))   # expired but in window
        self.make("too old", 45)
        r = self.client.get(self.url + "?days=30")
        self.assertEqual([u["title"] for u in r.data["results"]], ["recent", "older"])

    def test_keep_latest_when_nothing_recent(self):
        self.make("ancient", 200)
        self.make("older", 100)
        r = self.client.get(self.url + "?days=30&keep_latest=1")
        self.assertEqual([u["title"] for u in r.data["results"]], ["older"])
        self.assertEqual(self.client.get(self.url + "?days=30").data["results"], [])

    def test_bad_days_rejected(self):
        self.assertEqual(self.client.get(self.url + "?days=abc").status_code, 400)
