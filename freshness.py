"""Conservative same-calendar-day checks from source timestamps."""
import re
from datetime import datetime, timedelta, timezone

TEHRAN = timezone(timedelta(hours=3, minutes=30))
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
UNITS = {"ثانیه": 1, "دقیقه": 60, "ساعت": 3600, "روز": 86400}
WORDS = "صفر یک دو سه چهار پنج شش هفت هشت نه ده یازده دوازده".split()
AGE = re.compile(r"(\d{1,3}|" + "|".join(WORDS) + r"|چند)\s*(ثانیه|دقیقه|ساعت|روز)\s+پیش\b")


def tehran_now():
    return datetime.now(TEHRAN)


def publication(label, reference=None, now=None):
    """Allow for a rounded-down time unit. Exclude ambiguous midnight crossings."""
    now = now or tehran_now()
    reference = min(reference or now, now)
    text = " ".join(label.translate(DIGITS).replace("\u200c", " ").split())
    same_day = reference.date() == now.date()
    if text in {"امروز", "همین الان", "لحظاتی پیش", "هم اکنون", "دقایقی پیش"}:
        return text, same_day and (text == "امروز" or reference.hour > 0)
    match = AGE.search(text)
    if not match:
        return ("دیروز" if "دیروز" in text else ""), False
    value, unit = match.groups()
    if value == "چند":
        return match[0], False
    n = WORDS.index(value) if value in WORDS else int(value)
    earliest = reference - timedelta(seconds=(n + 1) * UNITS[unit])
    return match[0], earliest.date() == now.date()
