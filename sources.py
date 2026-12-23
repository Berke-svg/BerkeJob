"""Public listings, source-specific parsing and on-demand details."""
import json
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit, urlencode
from email.utils import parsedate_to_datetime
from freshness import TEHRAN, publication, tehran_now

import requests
from bs4 import BeautifulSoup

from jobs import KAR, JOB, matches, normalize, parse
from semantic import similarities

PAR = "https://parscoders.com"
QUERA = "https://quera.org"
JOYA = "https://jooiakar.com"
NAMES = {JOYA: "جویاکار", KAR: "کارلنسر", PAR: "پارس‌کدرز", QUERA: "کوئرا مگنت", JOB: "جابینجا"}
PATHS = {JOYA: r"/nw-\d+", KAR: r"/projects/[^/]+", PAR: r"/project/\d+(?:/[^/]+)?",
         QUERA: r"/magnet/jobs/[\w-]+", JOB: r"/companies/[^/]+/jobs/[^/]+(?:/[^/]+)?"}
CATEGORIES = {"python", "javascript", "php", "java", "android", "backend",
              "frontend", "junior", "senior", "mobile"}
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٬", "01234567890123456789,")


def origin(link):
    part = urlsplit(link)
    base = "https://" + part.netloc
    if (part.scheme == "https" and base in PATHS and
            re.fullmatch(PATHS[base], part.path.rstrip("/"))):
        return base
    return ""


def routes(url, skills):
    if url.startswith(JOB):
        category = next((s for s in skills if s in CATEGORIES), "")
        if "react" in skills:
            category = "reactjs"
        if "django" in skills and not category:
            category = "python"
        links = [JOYA + "/search/job?" + urlencode({"q": " ".join(skills)})]
        if category:
            links.append(QUERA + "/magnet/jobs/category/" + category)
        return links
    tag = next((s for s in skills if s in {"python", "wordpress", "php", "javascript"}), "")
    return [url, PAR + ("/project/skills/" + tag + "/" if tag else "/project/only-available/1")]


@dataclass
class Listing:
    title: str
    url: str
    text: str = ""
    city: str = ""
    remote: bool = False
    pay: str = ""
    ceiling: int = 0
    duration: str = ""
    description: str = ""
    published: str = ""
    today: bool = False
    score: float | None = None

    @property
    def source(self):
        return NAMES.get(origin(self.url), "")


def field(node, selector):
    element = node.select_one(selector)
    return " ".join(element.stripped_strings) if element else ""


def fill(item, text):
    item.text = " ".join(text.split())
    clean = item.text.translate(DIGITS)
    amount = re.search(r"(?:حداکثر بودجه|بودجه|حقوق)\s*[:：]?\s*(?:از\s*)?(\d[\d,]*(?:\s*تومان)?(?:\s*تا\s*\d[\d,]*)?\s*(?:میلیون)?\s*(?:تومان)?)", clean)
    if amount:
        item.pay = amount[0].strip()
        numbers = re.findall(r"[0-9]+", amount[1].replace(",", ""))
        if numbers and len(numbers[-1]) <= 15:
            item.ceiling = int(numbers[-1]) * (1000000 if "میلیون" in item.pay else 1)
    duration = re.search(r"(?:زمان پیشنهادی|مهلت برای انجام)\s*:?\s*(\d+)\s*(روز|ماه|ساعت|هفته)", clean)
    if duration:
        item.duration = " ".join(duration.groups())
    item.remote = bool(re.search(r"دور[ ‌]?کاری|\bremote\b", clean, re.I)) and not re.search(
        r"بدون (?:امکان )?دورکاری|دورکاری ندارد|عدم امکان دورکاری", clean)
    return item


def extract(html, url, skills, reference=None):
    if url.startswith(JOYA):
        found = {}
        for card in BeautifulSoup(html, "html.parser").select("a.employments-item[href]"):
            link = urljoin(url, card["href"])
            title = field(card, ".employments-card-title")
            if origin(link) != JOYA or not title or link in found:
                continue
            item = fill(Listing(title, link), " ".join(card.stripped_strings))
            for img in card.select("small img[src]"):
                if "map-marker" in img["src"]:
                    item.city = img.parent.get_text(strip=True).split(" - ")[0]
                if "clock-" in img["src"]:
                    item.published, item.today = publication(img.parent.get_text(strip=True), reference)
            found[link] = item
        return list(found.values())
    if url.startswith(JOB):
        return [fill(Listing(t, u), t) for t, u, _ in parse(html, url, skills) if origin(u)]
    selector = ("article" if url.startswith(QUERA) else
                ".project-list-item" if url.startswith(PAR) else "app-sidebar-project-card")
    found = {}
    for card in BeautifulSoup(html, "html.parser").select(selector):
        for a in card.select("a[href]"):
            link = urljoin(url, a["href"])
            title = " ".join(a.stripped_strings)
            base = origin(link)
            if not base or not url.startswith(base + "/") or not title or link in found:
                continue
            parts = list(card.stripped_strings)
            item = fill(Listing(title, link), " ".join(parts))
            if base == QUERA and len(parts) > 3:
                if not re.search(r"Junior|Senior|Mid-Level|Intern|وقت|دورکاری|پروژه", parts[3]):
                    item.city = parts[3]
            elif base == KAR:
                item.description = field(card, ".white-space-pre-line")
                if "وضعیت" in parts:
                    city = parts[parts.index("وضعیت") - 1]
                    if city in ("تهران", "مشهد", "شیراز", "تبریز", "اصفهان", "کرج", "قم", "رشت"):
                        item.city = city
            else:
                item.description = field(card, ".project-text")
            if base == PAR:
                time_node = card.select_one(".text-secondary.font-small-3")
                age = time_node.get_text(" ", strip=True) if time_node else ""
            else:
                age = parts[1] if len(parts) > 1 else ""
            item.published, item.today = publication(age, reference)
            found[link] = item
            break
    return list(found.values())


def fetch(url, listing=False):
    for _ in range(4):
        response = requests.get(url, timeout=(6, 16), allow_redirects=False)
        if not response.is_redirect:
            break
        target = urljoin(url, response.headers["Location"])
        if not target.startswith(JOYA + "/search/job") or not url.startswith(JOYA + "/search/job"):
            raise ValueError("Unexpected redirect")
        url = target
    if response.status_code != 200:
        raise ValueError(f"HTTP {response.status_code}")
    html = response.content.decode("utf8", "replace")
    if not listing:
        return html
    try:
        stamp = parsedate_to_datetime(response.headers["Date"]).astimezone(TEHRAN)
    except (KeyError, ValueError, TypeError, OverflowError):
        stamp = tehran_now()
    return html, stamp


def search(url, skills):
    links = routes(url, skills)
    results, status = [], []
    with ThreadPoolExecutor(max_workers=2) as pool:
        tasks = {link: pool.submit(fetch, link, True) for link in links}
        for link, task in tasks.items():
            try:
                html, stamp = task.result()
                items = extract(html, link, skills, stamp)
                results.extend(items)
                label = str(len(items)) if items else "فهرست قابل خواندن نبود"
            except (requests.RequestException, ValueError):
                label = "اتصال ناموفق"
            status.append((next(name for key, name in NAMES.items() if link.startswith(key)), link, label))
    return results, status


def detail(link):
    if origin(link) not in (QUERA, PAR, KAR):
        raise ValueError("unsupported")
    soup = BeautifulSoup(fetch(link), "html.parser")
    item = Listing("", link)
    if link.startswith(QUERA):
        for script in soup.select('script[type="application/ld+json"]'):
            try:
                data = json.loads(script.get_text())
            except ValueError:
                continue
            if isinstance(data, dict) and data.get("@type") == "JobPosting":
                item.description = BeautifulSoup(str(data.get("description", "")), "html.parser").get_text(" ", strip=True)
                break
    elif link.startswith(PAR):
        item.description = field(soup, "p.font-iranSans-regular.font-medium-1-responsive")
        fill(item, " ".join(soup.stripped_strings).partition("شرح پروژه")[2].partition("درباره کارفرما")[0])
    else:
        item.description = field(soup, ".white-space-pre-line")
        fill(item, " ".join(soup.stripped_strings).split("وضعیت")[0])
    return item


def shortlist(items, query, skills, personal, filters):
    city = normalize(filters.get("city", "").strip())
    minimum = int(filters.get("minimum") or 0)
    rows = []
    for item in items:
        if filters.get("period", "today") == "today" and filters.get("query") and not item.today:
            continue
        if (city and city != normalize(item.city)) or item.ceiling < minimum:
            continue
        if filters.get("remote") and not item.remote:
            continue
        text = item.title + " " + item.text
        hits = matches(text, skills)
        mine = matches(text, personal)
        if skills and item.url.startswith((JOYA, KAR, PAR, QUERA)):
            # Search results may contain sponsored cards unrelated to the requested role.
            compact = normalize(text).replace(" ", "")
            terms = [s for s in skills if s not in {"و", "با", "برای", "در", "به", "ساخت"}]
            if terms and not any(s in compact for s in terms):
                continue
        if filters.get("strict") and not hits:
            continue
        rows.append((item, list(dict.fromkeys(hits + mine)), mine))
    info = ""
    if rows and filters.get("ai"):
        try:
            scores = similarities(query + " " + " ".join(personal),
                                  [item.title + " " + item.text[:900] for item, _, _ in rows])
            for (item, _, _), score in zip(rows, scores):
                item.score = score
            info = "MiniLM فعال است • شباهت متنی، نه احتمال استخدام"
        except Exception:
            info = "مدل محلی آماده نبود؛ رتبه‌بندی با کلمات انجام شد."
    rows.sort(key=lambda r: (r[0].score or 0, len(r[1]), len(r[2])), reverse=True)
    return rows, info
