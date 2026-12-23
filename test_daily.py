from datetime import datetime, timedelta
from unittest import TestCase
from urllib.parse import parse_qs, urlsplit

from freshness import TEHRAN, publication
from jobs import plan, JOB, KAR
from sources import extract, routes, shortlist, JOYA, Listing, origin


class DailyTests(TestCase):
    now = datetime(2026, 12, 23, 10, 30, tzinfo=TEHRAN)

    def test_titles(self):
        for role in ["حسابدار", "پرستار", "مدیر پروژه", "کارشناس منابع انسانی", "راننده"]:
            url, skills = plan(role)
            self.assertTrue(url.startswith(JOB))
            self.assertEqual(parse_qs(urlsplit(routes(url, skills)[0]).query)["q"], [role])

    def test_freelance(self):
        self.assertEqual(plan("پروژه ترجمه")[0], KAR + "/jobs/translation")
        self.assertEqual(plan("پروژه لوگو")[0], KAR + "/jobs/logo-design")

    def test_midnight(self):
        for label in ["۲ ساعت پیش", "یک ساعت پیش", "3 دقیقه پیش"]:
            self.assertTrue(publication(label, self.now, self.now)[1])
        for label in ["۱۰ ساعت پیش", "دیروز", "", "۱ روز پیش", "ویژه"]:
            self.assertFalse(publication(label, self.now, self.now)[1])

    def test_old_page(self):
        self.assertFalse(publication("۵ دقیقه پیش", self.now - timedelta(days=1), self.now)[1])

    def test_origin(self):
        self.assertFalse(origin(JOYA + "/search/job"))
        self.assertEqual(origin(JOYA + "/nw-123"), JOYA)

    def test_card(self):
        html = """<a class="employments-item" href="/nw-123">
        <span class="employments-card-title">پرستار</span>
        <small><img src="map-marker-2.svg">رشت</small>
        <small><img src="clock-x.svg">۳ دقیقه پیش</small></a>"""
        item, = extract(html * 2, JOYA + "/search/job", [])
        self.assertEqual((item.title, item.city, item.published), ("پرستار", "رشت", "3 دقیقه پیش"))

    def test_period(self):
        items = [Listing("حسابدار", JOYA + "/nw-1", today=True),
                 Listing("حسابدار", JOYA + "/nw-2"),
                 Listing("آشپز", JOYA + "/nw-3", today=True)]
        for period, expected in [("today", 1), ("all", 2)]:
            rows, _ = shortlist(items, "", ["حسابدار"], [], {"period": period, "query": "حسابدار"})
            self.assertEqual(len(rows), expected)
