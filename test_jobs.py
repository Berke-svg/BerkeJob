import unittest
from unittest.mock import patch

from app import app
from sources import Listing
from jobs import JOB, KAR, parse, plan


class Tests(unittest.TestCase):
    def test_project(self):
        self.assertEqual(plan("پروژه پایتون")[0], KAR + "/jobs/python")

    def test_job(self):
        self.assertIn("keywords%5D=python", plan("استخدام پایتون")[0])

    def test_bare_title(self):
        self.assertTrue(plan("پایتون")[0].startswith(JOB))

    def test_empty(self):
        with self.assertRaises(ValueError):
            plan("استخدام")

    def test_override(self):
        self.assertTrue(plan("پایتون", "hire")[0].startswith(JOB))

    def test_rank(self):
        html = '<a href="/projects/a">وب</a><a href="/projects/b">ربات پایتون</a>'
        rows = parse(html * 2, KAR, ["python", "bot"])
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0][2], ["python", "bot"])

    def test_external(self):
        self.assertFalse(parse('<a href="https://other.ir/projects/x">X</a>', KAR, []))

    def test_job_html(self):
        html = '<a href="/companies/demo/jobs/123/title">Python</a>'
        self.assertEqual(parse(html, JOB, ["python"])[0][2], ["python"])

    @patch("app.search", return_value=([Listing("Python", KAR + "/projects/a", today=True)], []))
    def test_page(self, search):
        res = app.test_client().post("/", data={"query": "پروژه پایتون"})
        self.assertIn(b"/projects/a", res.data)

    @patch("app.search", return_value=([], []))
    def test_manual(self, search):
        res = app.test_client().post("/", data={"query": "استخدام جنگو"})
        self.assertIn(b"Ctrl+S", res.data)
