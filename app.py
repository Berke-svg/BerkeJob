import secrets
from pathlib import Path

import storage
import webbrowser
from threading import Timer

import requests
from flask import Flask, abort, redirect, render_template, request

from urllib.parse import quote
from itsdangerous import URLSafeSerializer, BadSignature
from freshness import tehran_now
from jobs import JOB, skill_list, plan, matches
from sources import Listing, detail, extract, origin, search, shortlist

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5_000_000


app.config["DB"] = Path(__file__).with_name("private.sqlite3")
TOKEN = secrets.token_urlsafe(32)


@app.post("/profile")
def save_profile():
    if request.form.get("token") != TOKEN:
        abort(403)
    storage.update_profile(app.config["DB"], request.form.get("skills", "").strip()[:300])
    return redirect("/")


@app.post("/bookmark")
def save_job():
    if request.headers.get("X-Token") != TOKEN:
        abort(403)
    url = request.form.get("url", "")
    title = request.form.get("title", "").strip()
    if not title or len(title) > 500 or len(url) > 4096 or not origin(url):
        abort(400)
    storage.bookmark(app.config["DB"], title, url, request.form.get("add") == "1")
    return "", 204


signer = URLSafeSerializer(secrets.token_hex(32))


@app.get("/details/<ticket>")
def details(ticket):
    try:
        link = signer.loads(ticket)
    except BadSignature:
        abort(400)
    try:
        item = detail(link)
    except (ValueError, requests.RequestException):
        item = Listing("", link)
    skills = skill_list(storage.profile(app.config["DB"]))
    return render_template("detail.html", item=item, hits=matches(item.description, skills))


@app.route("/", methods=["GET", "POST"])
def home():
    form = request.form
    query = form.get("query", "").strip()[:160]
    mode = form.get("mode", "auto")
    url, message, vision = "", "", ""
    items, status, skills = [], [], []
    db = app.config["DB"]
    profile = storage.profile(db)
    saved_rows = storage.favorites(db)
    saved_view = request.method == "GET" and "saved" in request.args
    if saved_view:
        items = [Listing(t, u) for t, u in saved_rows]
    elif request.method == "POST":
        try:
            url, skills = plan(query, mode)
            saved = request.files.get("saved")
            if url.startswith(JOB):
                vision = "https://jobvision.ir/jobs/keyword/" + quote(" ".join(skills), safe="")
            if saved:
                items = extract(saved.read().decode("utf8", "replace"), url, skills)
                for item in items:
                    item.today = False
                if items and form.get("period", "today") == "today":
                    message = "زمان ذخیرهٔ فایل مشخص نیست. برای خواندن فایل، همهٔ تاریخ‌ها را انتخاب کن."
                if not items:
                    message = "آگهی قابل خواندن در فایل پیدا نشد."
            else:
                items, status = search(url, skills)
        except ValueError as error:
            message = str(error)
    try:
        rows, info = shortlist(items, query, skills, skill_list(profile), form)
    except ValueError:
        rows, info, message = [], "", "مبلغ را با عدد صحیح وارد کن."
    if items and not rows and not message and form.get("period", "today") == "today":
        message = "در صفحه‌های بررسی‌شده آگهی امروز با این شرایط پیدا نشد. همهٔ تاریخ‌ها را هم امتحان کن."
    if items and not rows and not message:
        message = "آگهی منطبق با فیلترها پیدا نشد. فیلترها را کمتر کن."
    return render_template("index.html", query=query, mode=mode, rows=rows,
                           profile=profile, token=TOKEN, saved_view=saved_view,
                           links={link for _, link in saved_rows}, sign=signer.dumps,
                           message=message, url=url, hire=url.startswith(JOB),
                           status=status, vision=vision, info=info, checked=tehran_now().strftime("%Y-%m-%d %H:%M"))


if __name__ == "__main__":
    Timer(1, webbrowser.open, args=["http://127.0.0.1:5187/"]).start()
    app.run(host="127.0.0.1", port=5187, debug=False)
