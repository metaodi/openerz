import io
import textwrap
import unittest

from submit.app import create_app, neutralize, slugify
from submit.github import DryRunGitHub


CONFIG = textwrap.dedent("""\
    region: testregion
    zip: 8000
    start_date: 2027-01-01
    end_date: 2027-01-31
    collections:
      paper:
        - schedule:
            - every first Saturday of the month
      waste:
        - area: a
          schedule:
            - weekly every Friday
    exclude:
      - 2027-01-01
    """)


class SubmitTestCase(unittest.TestCase):
    def setUp(self):
        self.github = DryRunGitHub("metaodi/openerz")
        self.captcha_ok = True
        app = create_app(github=self.github, verify_captcha=lambda token: self.captcha_ok)
        app.testing = True
        self.client = app.test_client()

    def issue(self, ip="10.0.0.1", **fields):
        data = {"gemeinde": "Testhausen", "quelle_typ": "pdf", "quelle_url": "https://www.testhausen.ch/abfall"}
        data.update(fields)
        return self.client.post("/issue", data=data, headers={"Fly-Client-IP": ip},
                                content_type="multipart/form-data")


class PreviewTest(SubmitTestCase):
    def test_preview_returns_dates(self):
        r = self.client.post("/preview", json={"yaml": CONFIG})
        self.assertEqual(r.status_code, 200, r.get_json())
        data = r.get_json()
        dates = [(e["date"], e["waste_type"], e["area"]) for e in data["events"]]
        self.assertIn(("2027-01-02", "paper", ""), dates)
        # 2027-01-01 is a Friday, but excluded
        self.assertNotIn(("2027-01-01", "waste", "a"), dates)
        self.assertIn(("2027-01-08", "waste", "a"), dates)
        self.assertEqual(data["count"], 5)

    def test_preview_invalid_waste_type(self):
        r = self.client.post("/preview", json={"yaml": CONFIG.replace("paper:", "plastic:")})
        self.assertEqual(r.status_code, 422)
        self.assertIn("ungültig", r.get_json()["error"])

    def test_preview_invalid_rule(self):
        r = self.client.post("/preview", json={"yaml": CONFIG.replace("weekly every Friday", "blabla")})
        self.assertEqual(r.status_code, 422)

    def test_preview_invalid_yaml(self):
        r = self.client.post("/preview", json={"yaml": "region: [unclosed"})
        self.assertEqual(r.status_code, 422)

    def test_preview_date_range_limited(self):
        r = self.client.post("/preview", json={"yaml": CONFIG.replace("2027-01-31", "2030-01-31")})
        self.assertEqual(r.status_code, 422)


class IssueTest(SubmitTestCase):
    def test_creates_issue(self):
        r = self.issue(bemerkung="Der Kalender ist auf Seite 2.\nGrüngut nur im Sommer.", rolle="gemeinde")
        self.assertEqual(r.status_code, 200, r.get_json())
        self.assertEqual(len(self.github.issues), 1)
        issue = self.github.issues[0]
        self.assertEqual(issue["title"], "Neue Gemeinde: Testhausen")
        self.assertIn("https://www.testhausen.ch/abfall", issue["body"])
        self.assertIn("> Grüngut nur im Sommer.", issue["body"])
        self.assertIn("Gemeindeverwaltung", issue["body"])
        self.assertEqual(issue["labels"], ["neue-gemeinde"])

    def test_known_municipality_gets_research_status(self):
        r = self.issue(gemeinde="Bülach")
        self.assertEqual(r.status_code, 200, r.get_json())
        self.assertIn("Stand Recherche", self.github.issues[0]["body"])
        self.assertIsNotNone(r.get_json()["status"])

    def test_pdf_requires_link(self):
        r = self.issue(quelle_url="", bemerkung="Der Kalender liegt im Gemeindehaus auf.")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.get_json()["field"], "quelle_url")
        self.assertEqual(self.github.issues, [])

    def test_offline_requires_rules(self):
        r = self.issue(quelle_typ="papier", quelle_url="")
        self.assertEqual(r.get_json()["field"], "bemerkung")
        r = self.issue(quelle_typ="papier", quelle_url="", bemerkung="Kehricht jeden Dienstag, Papier jeden 1. Samstag")
        self.assertEqual(r.status_code, 200, r.get_json())
        self.assertIn("### Regeln", self.github.issues[0]["body"])

    def test_ignores_file_uploads(self):
        r = self.issue(pdf=(io.BytesIO(b"%PDF-1.4 test"), "kalender.pdf"))
        self.assertEqual(r.status_code, 200, r.get_json())
        self.assertNotIn("PDF:", self.github.issues[0]["body"])

    def test_requires_source(self):
        r = self.issue(quelle_typ="html", quelle_url="")
        self.assertEqual(r.status_code, 400)

    def test_rejects_bad_url(self):
        r = self.issue(quelle_url="javascript:alert(1)")
        self.assertEqual(r.get_json()["field"], "quelle_url")

    def test_honeypot(self):
        r = self.issue(website="http://spam.example")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.github.issues, [])

    def test_captcha(self):
        self.captcha_ok = False
        r = self.issue()
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.github.issues, [])

    def test_rate_limit(self):
        for _ in range(5):
            self.assertEqual(self.issue().status_code, 200)
        self.assertEqual(self.issue().status_code, 429)
        self.assertEqual(self.issue(ip="10.0.0.2").status_code, 200)


class MiscTest(SubmitTestCase):
    def test_gemeinden(self):
        data = self.client.get("/gemeinden").get_json()
        by_region = {g["region"]: g for g in data if g["region"]}
        self.assertEqual(by_region["adliswil"]["status"], "integriert")
        # region outside the research list
        self.assertIn("stgallen", by_region)

    def test_cors(self):
        r = self.client.get("/config", headers={"Origin": "https://metaodi.ch"})
        self.assertEqual(r.headers["Access-Control-Allow-Origin"], "https://metaodi.ch")
        r = self.client.get("/config", headers={"Origin": "https://evil.example"})
        self.assertNotIn("Access-Control-Allow-Origin", r.headers)

    def test_helpers(self):
        self.assertEqual(slugify("Wangen-Brüttisellen"), "wangen-bruettisellen")
        self.assertEqual(slugify("Wil (ZH)"), "wil-zh")
        self.assertNotIn("@metaodi", neutralize("hallo @metaodi"))
        self.assertNotIn("fixes #1", neutralize("fixes #1"))
        self.assertNotIn("#12", neutralize("siehe #12 und metaodi/openerz#12"))
        self.assertNotIn("GH-12", neutralize("siehe GH-12"))


if __name__ == "__main__":
    unittest.main()
