import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from app import app, TOKEN
from jobs import KAR, rank, skill_list, matches
import storage


class ProfileTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(app.config.update, DB=app.config["DB"])
        self.db = Path(temp.name) / "test.sqlite3"
        app.config["DB"] = self.db
        self.client = app.test_client()
        self.data = dict(title="Python example", url=KAR + "/projects/example", add="1")

    def post(self):
        return self.client.post("/bookmark", data=self.data, headers={"X-Token": TOKEN})

    def test_persistence(self):
        self.client.post("/profile", data=dict(token=TOKEN, skills="Python"))
        self.assertIn(b'value="Python"', app.test_client().get("/").data)

    def test_bookmarks(self):
        self.assertEqual(self.post().status_code, 204)
        self.post()
        self.assertEqual(len(storage.favorites(self.db)), 1)
        self.assertIn(b"Python example", self.client.get("/?saved").data)
        self.data["add"] = "0"
        self.post()
        self.assertFalse(storage.favorites(self.db))

    def test_bad_link(self):
        self.data["url"] = "https://other.invalid/"
        self.assertEqual(self.post().status_code, 400)

    def test_token(self):
        self.assertEqual(self.client.post("/bookmark", data=self.data).status_code, 403)

    def test_aliases(self):
        self.assertEqual(skill_list("Python، پایتون, Git"), ["python", "git"])

    def test_partial(self):
        self.assertEqual(matches("Django", ["go"]), [])

    def test_ranking(self):
        rows = [("Python", "a", ["python"]), ("Python Django", "b", ["python"])]
        top = rank(rows, ["python", "django"])[0]
        self.assertEqual(top[1:3], ("b", ["python", "django"]))
