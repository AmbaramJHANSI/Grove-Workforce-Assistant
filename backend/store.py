"""SQLite repository. Each plan transition and its history entry commit together."""

import sqlite3
from contextlib import closing
from .catalog import DATA


def initialize(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "CREATE TABLE IF NOT EXISTS progress(employee TEXT, course TEXT, status TEXT, PRIMARY KEY(employee,course))"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, employee TEXT, course TEXT, action TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP)"
        )
        if db.execute("PRAGMA user_version").fetchone()[0] == 0:
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='plan'").fetchone():
                for (key,) in db.execute("SELECT course FROM plan"):
                    if key in DATA["courses"]:
                        db.execute(
                            "INSERT OR IGNORE INTO progress VALUES ('mira',?,'saved')",
                            (key,),
                        )
            db.execute("PRAGMA user_version=1")


def snapshot(path, employee, key=None, status=None):
    with closing(sqlite3.connect(path, timeout=8)) as db, db:
        db.execute("BEGIN IMMEDIATE" if key else "BEGIN")
        states = dict(
            db.execute(
                "SELECT course,status FROM progress WHERE employee=? ORDER BY rowid",
                (employee,),
            )
        )
        if key and states.get(key) != status:
            if states.get(key) == "completed":
                raise ValueError("Completed courses stay on the record.")
            if status == "completed":
                if key not in states:
                    raise ValueError("Save this course first.")
                known = set(DATA["people"][employee]["skills"])
                known.update(
                    DATA["courses"][c][1] for c, v in states.items() if v == "completed"
                )
                needed = set(DATA["requires"].get(key, [])) - known
                if needed:
                    raise ValueError(
                        "Complete prerequisites first — " + ", ".join(sorted(needed))
                    )
            if status:
                db.execute(
                    "INSERT INTO progress VALUES (?,?,?) ON CONFLICT(employee,course) DO UPDATE SET status=excluded.status",
                    (employee, key, status),
                )
                states[key] = status
            else:
                db.execute(
                    "DELETE FROM progress WHERE employee=? AND course=?",
                    (employee, key),
                )
                states.pop(key, None)
            db.execute(
                "INSERT INTO history(employee,course,action) VALUES (?,?,?)",
                (employee, key, status or "removed"),
            )
        history = db.execute(
            "SELECT course,action,at FROM history WHERE employee=? ORDER BY id DESC LIMIT 10",
            (employee,),
        ).fetchall()
        return dict(
            saved=[k for k, v in states.items() if v == "saved"],
            completed=[k for k, v in states.items() if v == "completed"],
            history=history,
        )
