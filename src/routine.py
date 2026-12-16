"""Local, per-owner routines. Dates are calendar dates in the owner's time zone."""

from datetime import date, timedelta
import sqlite3


class Routine:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS tasks(
                id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, finished TEXT
            );
            CREATE TABLE IF NOT EXISTS habits(
                day TEXT, period TEXT, label TEXT, PRIMARY KEY(day,period,label)
            );
        """)

    def add(self, text):
        text = text.strip()
        if not text or len(text) > 400:
            raise ValueError("Task must be 1–400 characters")
        with self.db:
            return self.db.execute(
                "INSERT INTO tasks(title) VALUES (?)", (text,)
            ).lastrowid

    def finish(self, number, day):
        with self.db:
            return (
                self.db.execute(
                    "UPDATE tasks SET finished=? WHERE id=? AND finished IS NULL",
                    (day.isoformat(), number),
                ).rowcount
                == 1
            )

    def pending(self):
        return self.db.execute(
            "SELECT id,title FROM tasks WHERE finished IS NULL ORDER BY id"
        ).fetchall()

    def tick(self, day, period, label):
        with self.db:
            self.db.execute(
                "INSERT OR IGNORE INTO habits VALUES (?,?,?)",
                (day.isoformat(), period, label),
            )

    def done(self, day, period):
        return {
            r[0]
            for r in self.db.execute(
                "SELECT label FROM habits WHERE day=? AND period=?",
                (day.isoformat(), period),
            )
        }

    def week(self, day: date):
        dates = ((day - timedelta(days=6)).isoformat(), day.isoformat())
        tasks = [
            r[0]
            for r in self.db.execute(
                "SELECT title FROM tasks WHERE finished BETWEEN ? AND ? ORDER BY finished DESC,id",
                dates,
            )
        ]
        counts = self.db.execute(
            "SELECT period,label,count(*) FROM habits WHERE day BETWEEN ? AND ? GROUP BY period,label",
            dates,
        ).fetchall()
        return tasks, counts
