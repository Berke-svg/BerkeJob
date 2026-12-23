"""One private SQLite database per local installation."""
import sqlite3
from contextlib import closing


def execute(path, sql, args=()):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS profile (id INTEGER PRIMARY KEY, skills TEXT)")
        db.execute("""CREATE TABLE IF NOT EXISTS saved (
                       id INTEGER PRIMARY KEY, url TEXT UNIQUE, title TEXT)""")
        return db.execute(sql, args).fetchall()


def profile(path):
    rows = execute(path, "SELECT skills FROM profile WHERE id=1")
    return rows[0][0] if rows else ""


def update_profile(path, skills):
    execute(path, "INSERT OR REPLACE INTO profile VALUES (1, ?)", (skills,))


def favorites(path):
    return execute(path, "SELECT title, url FROM saved ORDER BY id DESC")


def bookmark(path, title, url, add):
    if add:
        execute(path, "INSERT OR IGNORE INTO saved(title,url) VALUES (?,?)", (title, url))
    else:
        execute(path, "DELETE FROM saved WHERE url=?", (url,))
