import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase

from foundx.models import Claim, Item
from rag.models import EmailLog
from rag.test_ingest import Base, mk

JPEG = b"\xff\xd8\xff" + b"0" * 6000
SENDER = "Lost and Found <lost_found@iitj.ac.in>"
TMP = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TMP)
class Ingest(Base):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP, ignore_errors=True)

    def test_mail_becomes_item_with_photo(self):
        msgs = {
            1: mk(SENDER, "Found: black wallet near LHC", "Collect from security. Call 98765 43210.",
                  attach=[("IMG_1.jpg", JPEG, "image", "jpeg")]),
            2: mk("lost_found@gmail.com", "Found: fake", "x"),                    # wrong domain
            3: mk("someone@iitj.ac.in", "Found: keys", "x"),                       # not the official address
            4: mk(SENDER, "Re: Lost: blue bottle", "Please help"),
        }
        stats, fake = self.run_with(msgs)
        self.assertEqual(Item.objects.count(), 2)
        a = Item.objects.get(title="Found: black wallet near LHC")
        self.assertEqual(a.kind, "found")
        self.assertTrue(a.image.name.endswith(".jpg"))
        self.assertNotIn("98765", a.description)
        b = Item.objects.get(title="Lost: blue bottle")
        self.assertEqual((b.kind, bool(b.image)), ("lost", False))
        self.assertEqual(EmailLog.objects.get(uid=1).clubs, "foundx")
        self.assertEqual(EmailLog.objects.get(uid=2).status, "skipped")
        self.assertEqual(EmailLog.objects.get(uid=3).status, "skipped")
        self.assertEqual(stats.failed, 0)

    def test_rerun_and_dry_run(self):
        msgs = {1: mk(SENDER, "Found: umbrella", "Red one")}
        out = []
        self.run_with(msgs, dry_run=True, out=out.append)
        self.assertIn("WOULD INGEST for FoundX", " ".join(out))
        self.assertEqual(Item.objects.count(), 0)
        self.run_with(msgs)
        self.run_with(msgs, days=30)
        self.assertEqual(Item.objects.count(), 1)

    def test_fake_image_is_not_stored(self):
        msgs = {1: mk(SENDER, "Found: thing", "x", attach=[("a.jpg", b"<script>alert(1)</script>" * 400, "image", "jpeg")])}
        self.run_with(msgs)
        self.assertFalse(Item.objects.get().image)


@override_settings(MEDIA_ROOT=TMP)
class Api(APITestCase):
    def setUp(self):
        U = get_user_model()
        self.a = U.objects.create_user("asha@iitj.ac.in", "asha@iitj.ac.in", "pw", first_name="Asha", last_name="Rao")
        self.b = U.objects.create_user("ben@iitj.ac.in", "ben@iitj.ac.in", "pw")
        self.staff = U.objects.create_user("sec@iitj.ac.in", "sec@iitj.ac.in", "pw", is_staff=True)
        self.found = Item.objects.create(kind="found", title="Wallet")
        self.lost = Item.objects.create(kind="lost", title="Bottle")
        self.url = f"/api/foundx/items/{self.found.id}/claims/"

    def test_list_is_public(self):
        r = self.client.get("/api/foundx/items/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual({i["title"] for i in r.data["results"]}, {"Wallet", "Bottle"})

    def test_claim_flow_and_public_names(self):
        self.assertEqual(self.client.post(self.url, {}, format="json").status_code, 403)   # login needed
        self.client.force_login(self.a)
        self.assertEqual(self.client.post(self.url, {"note": "Brown leather, has my ID"}, format="json").status_code, 201)
        self.assertEqual(self.client.post(self.url, {}, format="json").status_code, 400)   # only once
        self.client.force_login(self.b)
        self.client.post(self.url, {}, format="json")
        self.client.logout()
        rows = self.client.get(self.url).data["results"]                                   # public, no login
        self.assertEqual([r["name"] for r in rows], ["Asha Rao", "ben"])
        self.assertNotIn("@", str(rows))                                                   # no emails leak
        self.assertEqual(self.client.get("/api/foundx/items/").data["results"][0]["claim_count"] in (0, 2), True)

    def test_lost_item_uses_found_response(self):
        self.client.force_login(self.a)
        url = f"/api/foundx/items/{self.lost.id}/claims/"
        self.assertEqual(self.client.post(url, {"kind": "claim"}, format="json").status_code, 400)
        self.assertEqual(self.client.post(url, {"kind": "found"}, format="json").status_code, 201)

    def test_withdraw_and_note_limit(self):
        self.client.force_login(self.a)
        self.assertEqual(self.client.post(self.url, {"note": "x" * 201}, format="json").status_code, 400)
        self.client.post(self.url, {}, format="json")
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.assertEqual(Claim.objects.count(), 0)

    def test_only_staff_can_mark_returned_and_then_no_claims(self):
        item = f"/api/foundx/items/{self.found.id}/"
        self.client.force_login(self.a)
        self.assertEqual(self.client.patch(item, {"status": "returned"}, format="json").status_code, 403)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.patch(item, {"status": "returned"}, format="json").status_code, 200)
        self.client.force_login(self.a)
        self.assertEqual(self.client.post(self.url, {}, format="json").status_code, 400)
        res = self.client.get("/api/foundx/items/").data["results"]
        self.assertEqual(res[-1]["status"], "returned")                                    # open ones first

    def test_image_served_safely(self):
        from django.core.files.base import ContentFile
        self.found.image.save("photo.jpg", ContentFile(JPEG), save=True)
        r = self.client.get(f"/api/foundx/items/{self.found.id}/image/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "image/jpeg")
        self.assertEqual(r["X-Content-Type-Options"], "nosniff")
        self.assertEqual(self.client.get(f"/api/foundx/items/{self.lost.id}/image/").status_code, 404)
