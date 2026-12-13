from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from clubs.models import Club, Membership
from tickets.models import Ticket

U = get_user_model()


@override_settings(MEDIA_ROOT="media_test")
class TicketTests(APITestCase):
    def setUp(self):
        self.rob = Club.objects.create(slug="robotics", name="Robotics")
        self.ted = Club.objects.create(slug="tedx", name="TEDx")
        mk = lambda n: U.objects.create_user(n, password="x")
        self.alice, self.bob, self.carl, self.dana, self.erin = map(
            mk, ["alice", "bob", "carl", "dana", "erin"])
        Membership.objects.create(user=self.alice, club=self.rob, role="admin")
        Membership.objects.create(user=self.bob, club=self.rob, role="admin")
        Membership.objects.create(user=self.carl, club=self.rob)
        Membership.objects.create(user=self.dana, club=self.ted, role="admin")

    def login(self, u):
        self.client.force_authenticate(u)

    def make(self, **extra):
        self.login(self.carl)
        data = {"title": "Lab door broken", "description": "The lab door will not lock at night.",
                "category": "bug", "priority": "high", "assignees": [self.alice.id]}
        data.update(extra)
        return self.client.post("/api/clubs/robotics/tickets/", data, format="multipart")

    def test_create_rules(self):
        r = self.make()
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(self.make(assignees=[]).status_code, 400)
        self.assertEqual(self.make(assignees=[self.alice.id, self.bob.id, self.carl.id]).status_code, 400)
        self.assertEqual(self.make(assignees=[self.carl.id]).status_code, 400)   # not an admin
        self.assertEqual(self.make(assignees=[self.dana.id]).status_code, 400)   # other club admin
        self.assertEqual(self.make(title="x").status_code, 400)
        bad = SimpleUploadedFile("evil.exe", b"MZ")
        self.assertEqual(self.make(files=[bad]).status_code, 400)
        self.assertEqual(Ticket.objects.count(), 1)       # failed ones were rolled back
        good = SimpleUploadedFile("shot.png", b"\x89PNG....")
        self.assertEqual(self.make(files=[good]).status_code, 201)

    def test_privacy(self):
        tid = self.make().data["id"]
        for who in (self.erin, self.dana):
            self.login(who)
            self.assertEqual(self.client.get(f"/api/clubs/robotics/tickets/{tid}/").status_code, 404)
            self.assertEqual(self.client.get("/api/clubs/robotics/tickets/").data["results"], [])
            self.assertEqual(self.client.get("/api/clubs/robotics/tickets/stats/").status_code, 403)
            self.assertEqual(self.client.post(f"/api/clubs/robotics/tickets/{tid}/reply/", {"body": "hi"}).status_code, 404)
        # other club members cannot read through their own club's URL either
        self.login(self.dana)
        self.assertEqual(self.client.get(f"/api/clubs/tedx/tickets/{tid}/").status_code, 404)
        # another member of the same club cannot see it
        other = U.objects.create_user("zed", password="x")
        Membership.objects.create(user=other, club=self.rob)
        self.login(other)
        self.assertEqual(self.client.get(f"/api/clubs/robotics/tickets/{tid}/").status_code, 404)
        self.assertEqual(self.client.get("/api/clubs/robotics/tickets/").data["results"], [])
        # submitter and robotics admins can
        for who in (self.carl, self.alice, self.bob):
            self.login(who)
            self.assertEqual(self.client.get(f"/api/clubs/robotics/tickets/{tid}/").status_code, 200)

    def test_status_flow(self):
        tid = self.make().data["id"]
        url = f"/api/clubs/robotics/tickets/{tid}/"
        self.login(self.carl)
        self.assertEqual(self.client.patch(url, {"priority": "low"}, format="json").status_code, 403)
        self.assertEqual(self.client.patch(url, {"status": "reopened"}, format="json").status_code, 403)
        self.login(self.alice)
        for s in ("in_review", "in_progress", "resolved"):
            self.assertEqual(self.client.patch(url, {"status": s}, format="json").status_code, 200)
        r = self.client.patch(url, {"priority": "urgent", "assignees": [self.alice.id, self.bob.id],
                                    "tags": ["Wiring", "lab"], "category": "event"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        t = r.data["ticket"]
        self.assertEqual(t["priority"], "urgent")
        self.assertEqual(len(t["assignees"]), 2)
        self.assertEqual(sorted(t["tags"]), ["lab", "wiring"])
        self.assertTrue(any(m["kind"] == "event" for m in t["messages"]))
        self.assertEqual(self.client.patch(url, {"assignees": [self.dana.id]}, format="json").status_code, 400)
        self.login(self.carl)
        self.assertEqual(self.client.patch(url, {"status": "closed"}, format="json").status_code, 200)
        self.assertEqual(self.client.patch(url, {"status": "reopened"}, format="json").status_code, 200)

    def test_replies_and_attachments(self):
        tid = self.make().data["id"]
        base = f"/api/clubs/robotics/tickets/{tid}/"
        self.login(self.carl)
        f = SimpleUploadedFile("log.png", b"\x89PNGdata")
        r = self.client.post(base + "reply/", {"body": "screenshot", "files": [f]}, format="multipart")
        self.assertEqual(r.status_code, 201, r.data)
        self.login(self.alice)
        self.assertEqual(self.client.post(base + "reply/", {"body": "looking"}, format="multipart").status_code, 201)
        d = self.client.get(base).data["ticket"]
        att = d["messages"][0]["attachments"][0]
        self.assertTrue(d["messages"][1]["author_is_admin"])
        got = self.client.get(att["url"])
        self.assertEqual(got.status_code, 200)
        self.assertEqual(got["Content-Type"], "image/png")
        self.assertIn("sandbox", got["Content-Security-Policy"])
        got.close()
        for who in (self.erin, self.dana):
            self.login(who)
            self.assertEqual(self.client.get(att["url"]).status_code, 404)
        # document -> forced download
        self.login(self.carl)
        pdf = SimpleUploadedFile("a.pdf", b"%PDF-1")
        self.client.post(base + "reply/", {"body": "doc", "files": [pdf]}, format="multipart")
        self.login(self.alice)
        att = self.client.get(base).data["ticket"]["messages"][-1]["attachments"][0]
        got = self.client.get(att["url"])
        self.assertIn("attachment", got["Content-Disposition"])
        got.close()
        # closed ticket: member blocked, admin allowed
        t = Ticket.objects.get(pk=tid); t.status = "closed"; t.save()
        self.login(self.carl)
        self.assertEqual(self.client.post(base + "reply/", {"body": "hello"}, format="multipart").status_code, 400)
        self.login(self.alice)
        self.assertEqual(self.client.post(base + "reply/", {"body": "note"}, format="multipart").status_code, 201)

    def test_dashboard(self):
        a = self.make().data["id"]
        b = self.make(title="Cable missing", priority="low").data["id"]
        self.login(self.dana)
        tx = self.client.post("/api/clubs/tedx/tickets/", {"title": "Stage lights", "description": "Lights flicker badly",
                              "assignees": [self.dana.id]}, format="multipart").data["id"]
        Ticket.objects.filter(pk=a).update(due_at=timezone.now() - timedelta(days=1))
        self.login(self.alice)
        r = self.client.get("/api/clubs/robotics/tickets/").data
        self.assertTrue(r["is_admin"]); self.assertEqual(len(r["results"]), 2)
        self.assertEqual(self.client.get("/api/clubs/robotics/tickets/?q=cable").data["results"][0]["id"], b)
        self.assertEqual(self.client.get(f"/api/clubs/robotics/tickets/?q=%23{a}").data["results"][0]["id"], a)
        self.assertEqual(len(self.client.get("/api/clubs/robotics/tickets/?priority=high").data["results"]), 1)
        self.assertEqual(len(self.client.get(f"/api/clubs/robotics/tickets/?assignee={self.alice.id}").data["results"]), 2)
        self.assertEqual(len(self.client.get("/api/clubs/robotics/tickets/?assignee=none").data["results"]), 0)
        self.assertEqual(len(self.client.get("/api/clubs/robotics/tickets/?overdue=1").data["results"]), 1)
        self.assertEqual(len(self.client.get("/api/clubs/robotics/tickets/?from=2099-01-01").data["results"]), 0)
        self.assertEqual(self.client.get("/api/clubs/robotics/tickets/?from=garbage&assignee=abc").status_code, 200)
        s = self.client.get("/api/clubs/robotics/tickets/stats/").data
        self.assertEqual((s["open"], s["resolved"], s["overdue"], s["total"]), (2, 0, 1, 2))
        # bulk: tedx ticket id is ignored by robotics admin
        r = self.client.post("/api/clubs/robotics/tickets/bulk/",
                             {"ids": [a, b, tx], "action": "priority", "value": "urgent"}, format="json")
        self.assertEqual(r.data["updated"], 2)
        self.assertEqual(Ticket.objects.get(pk=tx).priority, "medium")
        r = self.client.post("/api/clubs/robotics/tickets/bulk/",
                             {"ids": [a, b], "action": "assign", "value": [self.bob.id]}, format="json")
        self.assertEqual(r.status_code, 200)
        self.client.post("/api/clubs/robotics/tickets/bulk/", {"ids": [a, b], "action": "close"}, format="json")
        s = self.client.get("/api/clubs/robotics/tickets/stats/").data
        self.assertEqual((s["open"], s["resolved"], s["overdue"]), (0, 2, 0))
        self.assertEqual(self.client.post("/api/clubs/robotics/tickets/bulk/",
                         {"ids": [a], "action": "nope"}, format="json").status_code, 400)
        self.login(self.carl)
        self.assertEqual(self.client.post("/api/clubs/robotics/tickets/bulk/",
                         {"ids": [a], "action": "close"}, format="json").status_code, 403)
        self.login(self.dana)
        self.assertEqual(self.client.post("/api/clubs/robotics/tickets/bulk/",
                         {"ids": [a], "action": "close"}, format="json").status_code, 403)

    def test_canned_and_admin_list(self):
        self.login(self.alice)
        r = self.client.post("/api/clubs/robotics/tickets/canned/", {"title": "Thanks", "body": "Thanks, on it."}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(len(self.client.get("/api/clubs/robotics/tickets/canned/").data), 1)
        self.login(self.carl)
        self.assertEqual(self.client.get("/api/clubs/robotics/tickets/canned/").status_code, 403)
        self.assertEqual(len(self.client.get("/api/clubs/robotics/admins/").data), 2)
        self.login(self.dana)
        self.assertEqual(self.client.delete(f"/api/clubs/robotics/tickets/canned/{r.data['id']}/").status_code, 403)
        self.login(self.alice)
        self.assertEqual(self.client.delete(f"/api/clubs/robotics/tickets/canned/{r.data['id']}/").status_code, 204)

    def test_anonymous(self):
        self.client.force_authenticate(None)
        self.assertIn(self.client.get("/api/clubs/robotics/tickets/").status_code, (401, 403))
