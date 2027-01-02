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
        r = self.client.post("/preview", json={"yaml": CONFIG.replace("paper:", "unknown_type:")})
        self.assertEqual(r.status_code, 422)
        self.assertIn("ungültig", r.get_json()["error"])

    def test_preview_glass(self):
        r = self.client.post("/preview", json={"yaml": CONFIG.replace("paper:", "glass:")})
        self.assertEqual(r.status_code, 200, r.get_json())
        self.assertIn(("2027-01-02", "glass"), [(e["date"], e["waste_type"]) for e in r.get_json()["events"]])

    def test_preview_invalid_rule(self):
        r = self.client.post("/preview", json={"yaml": CONFIG.replace("weekly every Friday", "blabla")})
        self.assertEqual(r.status_code, 422)

    def test_preview_invalid_yaml(self):
        r = self.client.post("/preview", json={"yaml": "region: [unclosed"})
        self.assertEqual(r.status_code, 422)

    def test_preview_date_range_limited(self):
        r = self.client.post("/preview", json={"yaml": CONFIG.replace("2027-01-31", "2030-01-31")})
        self.assertEqual(r.status_code, 422)


class FeedbackTest(SubmitTestCase):
    def feedback(self, ip="10.0.0.1", **fields):
        data = {"art": "problem", "nachricht": "Der Kehricht-Termin vom 3. Mai stimmt nicht."}
        data.update(fields)
        return self.client.post("/feedback", data=data, headers={"Fly-Client-IP": ip},
                                content_type="multipart/form-data")

    def test_creates_issue_without_municipality(self):
        r = self.feedback(art="frage", nachricht="Gibt es eine Alexa-Anbindung?")
        self.assertTrue(r.get_json()["ok"])
        issue = self.github.issues[0]
        self.assertTrue(issue["title"].startswith("Frage – Gibt es"))
        self.assertEqual(issue["labels"], ["feedback", "frage"])
        self.assertIn("> Gibt es eine Alexa-Anbindung?", issue["body"])

    def test_known_municipality(self):
        r = self.feedback(gemeinde="Bülach", rolle="einwohner", name="Anna")
        self.assertTrue(r.get_json()["ok"])
        issue = self.github.issues[0]
        self.assertIn("Problem: Bülach", issue["title"])
        self.assertIn("Stand Recherche", issue["body"])
        self.assertIn("Einwohner/in (Anna)", issue["body"])

    def test_unknown_municipality_is_accepted(self):
        r = self.feedback(gemeinde="Nirgendwo")
        self.assertTrue(r.get_json()["ok"])
        self.assertNotIn("Stand Recherche", self.github.issues[0]["body"])

    def test_validation(self):
        self.assertEqual(self.feedback(art="spam").status_code, 400)
        self.assertEqual(self.feedback(nachricht="kurz").status_code, 400)
        self.assertEqual(self.feedback(rolle="chef").status_code, 400)
        self.assertEqual(self.github.issues, [])

    def test_honeypot(self):
        self.feedback(website="http://spam.example")
        self.assertEqual(self.github.issues, [])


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
        for origin in ("https://openerz.ch", "https://metaodi.ch"):
            r = self.client.get("/config", headers={"Origin": origin})
            self.assertEqual(r.headers["Access-Control-Allow-Origin"], origin)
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


NEW_CONFIG = textwrap.dedent("""\
    region: testhausen
    name: Testhausen
    canton: ZH
    zip: 9999
    start_date: 2027-01-01
    end_date: 2027-12-31
    status: done

    collections:
      waste:
        - schedule:
            - weekly every Monday
            - 2027-03-30 # Ersatz für Ostermontag
      paper:
        - schedule:
            - every first Saturday of the month

    exclude:
      - 2027-03-29 # Ostermontag
    """)


class EditorTest(unittest.TestCase):
    def setUp(self):
        import os
        self.root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.github = DryRunGitHub("metaodi/openerz", root=self.root)
        app = create_app(github=self.github, root=self.root, verify_captcha=lambda token: True)
        app.testing = True
        self.client = app.test_client()

    def pr(self, ip="10.0.0.9", **fields):
        data = {"gemeinde": "Testhausen", "yaml": NEW_CONFIG, "quelle_url": "https://www.testhausen.ch/abfall.pdf"}
        data.update(fields)
        return self.client.post("/pr", json=data, headers={"Fly-Client-IP": ip})

    def test_holidays(self):
        data = self.client.get("/feiertage?jahr=2027&kanton=ZH").get_json()
        by_name = {h["name"]: h for h in data}
        self.assertEqual(by_name["Ostermontag"]["date"], "2027-03-29")
        self.assertTrue(by_name["Berchtoldstag"]["default"])
        self.assertFalse(by_name["Fronleichnam"]["default"])
        sz = {h["name"]: h for h in self.client.get("/feiertage?jahr=2027&kanton=SZ").get_json()}
        self.assertTrue(sz["Fronleichnam"]["default"])
        self.assertEqual(self.client.get("/feiertage?jahr=2027&kanton=XX").status_code, 400)

    def test_preview_lists_excluded_dates(self):
        data = self.client.post("/preview", json={"yaml": NEW_CONFIG}).get_json()
        self.assertEqual(data["excluded"], [{"date": "2027-03-29", "waste_type": "waste", "area": ""}])
        self.assertIn({"date": "2027-03-30", "waste_type": "waste", "area": ""}, data["events"])

    def test_preview_with_holidays_keyword(self):
        yaml_text = NEW_CONFIG.replace("  - 2027-03-29 # Ostermontag", "  - holidays")
        data = self.client.post("/preview", json={"yaml": yaml_text}).get_json()
        excluded = {(e["date"], e["waste_type"]) for e in data["excluded"]}
        self.assertIn(("2027-03-29", "waste"), excluded)  # Ostermontag
        self.assertIn(("2027-05-17", "waste"), excluded)  # Pfingstmontag
        self.assertNotIn({"date": "2027-03-29", "waste_type": "waste", "area": ""}, data["events"])

    def test_new_region(self):
        r = self.pr()
        self.assertEqual(r.status_code, 200, r.get_json())
        files = self.github.branches[self.github.pulls[0]["head"]]
        config = files["config/regions/testhausen.yml"]
        self.assertTrue(config.startswith("# Testhausen: erfasst mit dem Regel-Editor"))
        self.assertIn("# Quelle: https://www.testhausen.ch/abfall.pdf", config)
        self.assertIn("'testhausen',", files["test/test.api.js"])
        self.assertIn("name: Testhausen", config)
        self.assertNotIn("docs/assets/js/app.js", files)
        self.assertIn("New region `testhausen` (Testhausen)", files["CHANGELOG.md"])
        pull = self.github.pulls[0]
        self.assertEqual(pull["title"], "Neue Gemeinde: Testhausen (Regel-Editor)")
        self.assertEqual(pull["labels"], ["neue-gemeinde"])
        self.assertIn("- [x] Region in `test/test.api.js` ergänzt", pull["body"])
        self.assertIn("2027-03-29 `waste`", pull["body"])

    def test_new_region_needs_name_and_canton(self):
        r = self.pr(yaml=NEW_CONFIG.replace("canton: ZH\n", ""))
        self.assertEqual(r.status_code, 422)
        self.assertIn("canton", r.get_json()["error"])

    def test_new_region_must_not_exist(self):
        r = self.pr(yaml=NEW_CONFIG.replace("region: testhausen", "region: embrach"))
        self.assertEqual(r.status_code, 409)
        self.assertEqual(self.github.pulls, [])

    def test_new_region_validation(self):
        self.assertEqual(self.pr(yaml=NEW_CONFIG.replace("status: done", "status: todo")).status_code, 422)
        self.assertEqual(self.pr(yaml=NEW_CONFIG.replace("region: testhausen", "region: Test Hausen")).status_code, 422)
        self.assertEqual(self.pr(yaml="region: testhausen\ncache:\n  calendar: x\n").status_code, 422)
        self.assertEqual(self.pr(quelle_url="").get_json()["field"], "quelle_url")
        # validation errors do not count for the rate limit (3 pull requests per hour)
        for _ in range(3):
            self.assertEqual(self.pr().status_code, 200)
        self.assertEqual(self.pr().status_code, 429)
        self.assertEqual(len(self.github.pulls), 3)

    def test_load_region(self):
        data = self.client.get("/regionen/embrach").get_json()
        self.assertTrue(data["editierbar"])
        self.assertEqual(data["config"]["region"], "embrach")
        self.assertIsInstance(data["config"]["start_date"], str)
        self.assertFalse(self.client.get("/regionen/adliswil").get_json()["editierbar"])
        self.assertEqual(self.client.get("/regionen/gibtsnicht").status_code, 404)
        self.assertEqual(self.client.get("/regionen/..%2Fpackage").status_code, 404)

    def test_update_region(self):
        with open(f"{self.root}/config/regions/embrach.yml", encoding="utf-8") as f:
            text = f.read()
        r = self.pr(gemeinde="Embrach", yaml=text, modus="aendern")
        self.assertEqual(r.status_code, 422, r.get_json())  # no change
        changed = text.replace("\nexclude:\n", "\nexclude:\n  - 2026-07-07 # Test\n", 1)
        self.assertNotEqual(changed, text)
        r = self.pr(gemeinde="Embrach", yaml=changed, modus="aendern", ip="10.0.0.10")
        self.assertEqual(r.status_code, 200, r.get_json())
        self.assertGreater(r.get_json()["removed"], 0)
        pull = self.github.pulls[0]
        self.assertEqual(pull["title"], "Gemeinde ändern: Embrach (Regel-Editor)")
        self.assertEqual(list(self.github.branches[pull["head"]]), ["config/regions/embrach.yml"])
        self.assertIn("Entfallene Termine", pull["body"])

    def test_update_keeps_cache_and_locked_types(self):
        with open(f"{self.root}/config/regions/uetikon.yml", encoding="utf-8") as f:
            text = f.read()
        r = self.pr(gemeinde="Uetikon", yaml=text.replace("cache/uetikon.csv", "cache/x.csv"), modus="aendern")
        self.assertEqual(r.status_code, 422)
        self.assertIn("cache", r.get_json()["error"])
