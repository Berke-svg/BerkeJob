import unittest
from unittest.mock import patch
from app import app
from sources import KAR, QUERA, PAR, Listing, detail, extract, fill, origin, shortlist, search


class SourceTests(unittest.TestCase):
    def test_quera(self):
        html = '<article><a href="/magnet/jobs/abc">Python</a><i>دیروز</i><i>A</i><i>تهران</i><i>امکان دورکاری</i></article>'
        item = extract(html, QUERA + "/magnet/jobs", [])[0]
        self.assertEqual(item.city, "تهران")
        self.assertTrue(item.remote)

    def test_pars(self):
        html = '<div class="project-list-item"><a href="/project/123/x">A</a> حداکثر بودجه: ۲,۰۰۰,۰۰۰ تومان</div>'
        item = extract(html, PAR + "/project/", [])[0]
        self.assertEqual(item.ceiling, 2000000)

    def test_duration(self):
        item = fill(Listing("test", ""), "بودجه از ۱۰۰ تومان تا ۲۰۰ تومان زمان پیشنهادی ۱۰ روز")
        self.assertEqual((item.duration, item.ceiling), ("10 روز", 200))

    def test_missing(self):
        for key in ["city", "minimum", "remote"]:
            self.assertFalse(shortlist([Listing("a", "")], "", [], [], {key: "1"})[0])

    def test_negation(self):
        self.assertFalse(fill(Listing("", ""), "بدون امکان دورکاری").remote)

    def test_lookalike(self):
        self.assertFalse(origin(QUERA + ".example.org/magnet/jobs/a"))

    @patch("sources.fetch", return_value='<script type="application/ld+json">{"@type":"JobPosting","description":"<b>Python</b>"}</script>')
    def test_full(self, fetch):
        self.assertEqual(detail(QUERA + "/magnet/jobs/abc").description, "Python")

    def test_unsigned(self):
        self.assertEqual(app.test_client().get("/details/abc").status_code, 400)

    @patch("sources.similarities", return_value=[0.1, 0.7])
    def test_semantic(self, model):
        rows, _ = shortlist([Listing("A", ""), Listing("B", "")], "x", [], [], {"ai": "on"})
        self.assertEqual(rows[0][0].title, "B")

    @patch("sources.fetch", side_effect=ValueError)
    def test_failures(self, fetch):
        rows, statuses = search(KAR + "/jobs/python", ["python"])
        self.assertEqual((len(rows), len(statuses)), (0, 2))
