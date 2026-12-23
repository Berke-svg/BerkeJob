"""Small, deterministic routing and ranking functions."""
import re
from urllib.parse import urlencode, urljoin, urlsplit

from bs4 import BeautifulSoup

KAR = "https://www.karlancer.com"
JOB = "https://jobinja.ir"
SKILLS = {"php": "پی اچ پی", "java": "جاوا", "frontend": "فرانت اند", "android": "اندروید", "senior": "سینیور", "python": "پایتون", "django": "جنگو", "wordpress": "وردپرس",
          "react": "ری اکت", "javascript": "جاوا اسکریپت", "sql": "اس کیو ال",
          "bot": "ربات", "backend": "بک اند", "junior": "جونیور"}


def normalize(text):
    text = text.lower().replace("ي", "ی").replace("ك", "ک").replace("\u200c", " ")
    for key, alias in sorted(SKILLS.items(), key=lambda pair: -len(pair[1])):
        text = text.replace(alias, key)
    return text


CATEGORIES = {
    "python": "python", "wordpress": "wordpress", "ترجمه": "translation",
    "مترجم": "translation", "گرافیک": "graphic-design", "لوگو": "logo-design",
    "محتوا": "content", "معماری": "architectural-design", "فتوشاپ": "adobe-photoshop",
    "سئو": "seo", "ادمین": "assistant", "الکترونیک": "electronics",
}


def plan(text, mode="auto"):
    words = normalize(text)
    project = bool(re.search(r"(?:^|\s)(پروژه ای|فریلنس\w*|freelance)\b", words))
    if words.startswith("پروژه ") and not words.startswith("پروژه های استخدام"):
        project = True
    if mode == "auto":
        mode = "project" if project else "hire"
    # Preserve job titles such as مدیر پروژه and کارشناس تولید محتوا.
    words = re.sub(r"^(?:من |دنبال |به دنبال |استخدامی? |فرصت شغلی |شغل |کار برای |فریلنس |فریلنسری |freelance |یه |یک )+", "", words)
    if mode == "project":
        words = re.sub(r"^پروژه(?: ای)?\s+", "", words)
    words = re.sub(r"\b(?:امروز|فریلنسری|فریلنس|freelance|employment|میخوام|میخواهم|می گردم|هستم)\b", " ", words)
    tokens = re.findall(r"[\w+#]+", words)
    if not tokens or tokens in (["استخدام"], ["پروژه"]):
        raise ValueError("عنوان شغل را وارد کن.")
    skills = list(dict.fromkeys(tokens))
    if mode == "hire":
        return JOB + "/jobs?" + urlencode({"filters[keywords]": " ".join(tokens)}), skills
    category = next((CATEGORIES[t] for t in skills if t in CATEGORIES), "")
    return KAR + ("/jobs/" + category if category else "/search"), skills


def parse(html, url, skills):
    project = urlsplit(url).netloc == urlsplit(KAR).netloc
    seen = set()
    rows = []
    for link in BeautifulSoup(html, "html.parser").select("a[href]"):
        target = urlsplit(urljoin(url, link["href"]))
        if target.scheme != "https" or target.netloc != urlsplit(url).netloc:
            continue
        pattern = r"/projects/[^/]+" if project else r"/companies/[^/]+/jobs/[^/]+"
        title = " ".join(link.stripped_strings)
        if not re.match(pattern, target.path) or not title or target.path in seen:
            continue
        seen.add(target.path)
        hits = matches(title, skills)
        rows.append((title, target._replace(fragment="").geturl(), hits))
    return sorted(rows, key=lambda row: -len(row[2]))


def skill_list(raw):
    parts = re.split("[,،;؛]", normalize(raw))
    return list(dict.fromkeys(s.strip() for s in parts if s.strip()))[:20]


def matches(title, skills):
    words = normalize(title)
    return [s for s in skills if re.search(r"(?<!\w)" + re.escape(s) + r"(?!\w)", words)]


def rank(rows, skills):
    """Count each skill once, even if it is in both query and profile."""
    scored = []
    for title, url, hits in rows:
        personal = matches(title, skills)
        unique = list(dict.fromkeys(hits + personal))
        scored.append((title, url, unique, personal))
    return sorted(scored, key=lambda row: (-len(row[2]), -len(row[3])))
