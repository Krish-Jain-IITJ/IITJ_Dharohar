import unittest
from email import message_from_string

from rag.filters import ClubRule, decide, is_personal
from rag.redact import redact

ROB = ClubRule("robotics", official_senders={"robotics@iitj.ac.in"})
TED = ClubRule("tedx", official_senders={"sg@iitj.ac.in"}, subject_keywords=["tedx"])
FEST = ClubRule("ignus", official_senders={"sg@iitj.ac.in"}, subject_keywords=["ignus"],
                blocked_keywords=["cancelled"])
LISTY = ClubRule("devlup", list_ids={"devlup.lists.iitj.ac.in"})
RULES = [ROB, TED, FEST, LISTY]


def mail(frm, subject="Hello", extra=""):
    return message_from_string(f"From: {frm}\nSubject: {subject}\n{extra}\nbody")


class T(unittest.TestCase):
    def test_official_sender_ok(self):
        d = decide(mail("Robotics Club <robotics@iitj.ac.in>"), RULES)
        self.assertTrue(d.ok); self.assertEqual(d.clubs, ["robotics"])

    def test_case_and_display_name_spoof(self):
        d = decide(mail('"robotics@iitj.ac.in" <evil@gmail.com>'), RULES)
        self.assertFalse(d.ok)                       # real address is gmail
        self.assertTrue(decide(mail("R <ROBOTICS@IITJ.AC.IN>"), RULES).ok)

    def test_domain_rules(self):
        for bad in ("robotics@gmail.com", "robotics@iitj.ac.in.evil.com",
                    "robotics@eviitj.ac.in", "robotics@iitj.ac.inx.com"):
            self.assertFalse(decide(mail(bad), RULES).ok, bad)
        sub = ClubRule("x", official_senders={"a@lists.iitj.ac.in"})
        self.assertTrue(decide(mail("a@lists.iitj.ac.in"), [sub]).ok)   # subdomain ok

    def test_personal_blocked(self):
        for p in ("b23cs1010@iitj.ac.in", "M22MC001@iitj.ac.in", "p21ee003@iitj.ac.in"):
            self.assertTrue(is_personal(p.lower()))
            d = decide(mail(p), RULES)
            self.assertFalse(d.ok); self.assertEqual(d.reason, "personal address")

    def test_unknown_person_not_listed(self):
        self.assertFalse(decide(mail("some.prof@iitj.ac.in"), RULES).ok)

    def test_admin_can_whitelist_personal_address(self):
        r = ClubRule("x", official_senders={"b23cs1010@iitj.ac.in"})
        self.assertTrue(decide(mail("b23cs1010@iitj.ac.in"), [r]).ok)

    def test_keyword_routing(self):
        d = decide(mail("sg@iitj.ac.in", "TEDx volunteer call"), RULES)
        self.assertEqual(d.clubs, ["tedx"])
        d = decide(mail("sg@iitj.ac.in", "Ignus schedule"), RULES)
        self.assertEqual(d.clubs, ["ignus"])
        self.assertFalse(decide(mail("sg@iitj.ac.in", "Ignus cancelled"), RULES).ok)
        self.assertFalse(decide(mail("sg@iitj.ac.in", "Lunch menu"), RULES).ok)

    def test_list_id_route(self):
        m = mail("prof.x@iitj.ac.in", extra="List-Id: DevlUp <devlup.lists.iitj.ac.in>")
        self.assertEqual(decide(m, RULES).clubs, ["devlup"])
        m = mail("prof.x@iitj.ac.in", extra="List-Id: <other.lists.iitj.ac.in>")
        self.assertFalse(decide(m, RULES).ok)
        # personal id posting to the list is still blocked
        m = mail("b23cs1010@iitj.ac.in", extra="List-Id: <devlup.lists.iitj.ac.in>")
        self.assertFalse(decide(m, RULES).ok)

    def test_auto_reply_and_auth(self):
        self.assertFalse(decide(mail("robotics@iitj.ac.in", extra="Auto-Submitted: auto-replied"), RULES).ok)
        bad = "Authentication-Results: mx.google.com; spf=fail smtp.mailfrom=iitj.ac.in; dmarc=fail"
        self.assertFalse(decide(mail("robotics@iitj.ac.in", extra=bad), RULES).ok)
        good = "Authentication-Results: mx.google.com; dkim=pass header.i=@iitj.ac.in; spf=pass"
        self.assertTrue(decide(mail("robotics@iitj.ac.in", extra=good), RULES).ok)
        # attacker-added header BELOW the real one cannot override it
        spoof = ("Authentication-Results: mx.google.com; dmarc=fail\n"
                 "Authentication-Results: mx.google.com; dkim=pass")
        self.assertFalse(decide(mail("robotics@iitj.ac.in", extra=spoof), RULES).ok)

    def test_multiple_or_missing_from(self):
        self.assertFalse(decide(mail("robotics@iitj.ac.in, other@iitj.ac.in"), RULES).ok)
        self.assertFalse(decide(message_from_string("Subject: hi\n\nx"), RULES).ok)

    def test_encoded_subject(self):
        m = mail("sg@iitj.ac.in", "=?utf-8?q?TEDx_talk?=")
        self.assertEqual(decide(m, RULES).clubs, ["tedx"])

    def test_redact(self):
        t = "Call 98765 43210 or +91-9876543210, mail me@x.com or robotics@iitj.ac.in"
        r = redact(t, keep_emails=["robotics@iitj.ac.in"])
        self.assertNotIn("98765", r); self.assertNotIn("me@x.com", r)
        self.assertIn("robotics@iitj.ac.in", r)
        self.assertEqual(redact("Room 2024 at 5000 pm"), "Room 2024 at 5000 pm")


if __name__ == "__main__":
    unittest.main()
