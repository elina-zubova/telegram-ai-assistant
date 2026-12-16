"""Local, single-owner journal. The inbox is isolated from the assistant context."""

import re
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

LABELS = {
    "idea": ("Идея", "Idea"),
    "content": ("Для блога", "Content"),
    "note": ("Заметка", "Note"),
    "remember": ("Запомнить", "Memory"),
    "mood": ("Настроение", "Mood"),
    "food": ("Питание", "Food"),
    "workout": ("Движение", "Movement"),
    "goal": ("Цель", "Goal"),
    "gratitude": ("Благодарность", "Gratitude"),
    "expense": ("Расход", "Expense"),
    "morning": ("Утро", "Morning"),
    "evening": ("Вечер", "Evening"),
}
LISTS = {
    "ideas": ("idea", "content"),
    "goals": ("goal",),
    "memory": ("remember",),
    "notes": ("note",),
}


def expense(value):
    match = re.fullmatch(r"(\d{1,10}(?:[.,]\d{1,3})?) +([A-Za-z]{3}) +(.+)", value)
    if not match or not (amount := Decimal(match[1].replace(",", "."))):
        raise ValueError("Use /expense 12.50 EUR lunch")
    return amount, match[2].upper(), match[3].strip()


class Journal:
    def __init__(self, routine, ru=False):
        self.routine = routine
        self.db = routine.db
        self.ru = ru
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS journal(id INTEGER PRIMARY KEY,day TEXT,kind TEXT,body TEXT);
        CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY,role TEXT,body TEXT);
        CREATE TABLE IF NOT EXISTS detail(task INTEGER PRIMARY KEY,due TEXT,priority TEXT);
        CREATE TABLE IF NOT EXISTS inbox(source INTEGER, mid INTEGER, stamp INTEGER, body TEXT,
                                          PRIMARY KEY(source,mid));
        """)

    def tr(self, ru, en):
        return ru if self.ru else en

    def title(self, k):
        return LABELS[k][0 if self.ru else 1]

    def entries(self, day, days=7, kinds=None):
        start = (day - timedelta(days=days - 1)).isoformat() if days else "0001-01-01"
        return [
            (d, k, t)
            for d, k, t in self.db.execute(
                "SELECT day,kind,body FROM journal WHERE day BETWEEN ? AND ? ORDER BY day DESC,id DESC",
                (start, day.isoformat()),
            )
            if not kinds or k in kinds
        ]

    def listing(self, day, kinds, days=0):
        return "\n".join(
            f"{d} · {self.title(k)} · {t}"
            for d, k, t in self.entries(day, days, kinds)[:40]
        ) or self.tr("Пока нет записей.", "No entries yet.")

    def finance(self, day, days=7):
        entries = self.entries(day, days, ["expense"])
        totals = defaultdict(Decimal)
        lines = []
        for d, _, t in entries:
            amount, currency, item = expense(t)
            totals[currency] += amount
            lines.append(f"{d} · {item} · {amount} {currency}")
        heading = (
            self.tr("Расходы", "Spending")
            + " · "
            + " / ".join(f"{v} {k}" for k, v in sorted(totals.items()))
        )
        return (
            "\n".join([heading, *lines])
            if totals
            else self.tr("Нет записанных расходов.", "No expenses logged.")
        )

    def tasks(self):
        return self.db.execute("""SELECT id,title,due,priority FROM tasks LEFT JOIN detail ON task=id
            WHERE finished IS NULL ORDER BY CASE priority WHEN 'high' THEN 0 WHEN 'low' THEN 2 ELSE 1 END,
            due IS NULL,due,id""").fetchall()

    def task_text(self, row):
        n, title, due, priority = row
        return (
            f"{n}. {title}"
            + (" · " + due if due else "")
            + {"high": " ↑", "low": " ↓"}.get(priority, "")
        )

    def task_list(self):
        return "\n".join(map(self.task_text, self.tasks())) or self.tr(
            "Все задачи закрыты.", "No open tasks."
        )

    def report(self, day, days):
        start = (day - timedelta(days=days - 1)).isoformat()
        tasks = self.db.execute(
            "SELECT title FROM tasks WHERE finished BETWEEN ? AND ? ORDER BY finished,id",
            (start, day.isoformat()),
        ).fetchall()
        lines = [
            self.tr("Итоги дня", "Today")
            if days == 1
            else self.tr("Неделя", "Week") + f" · {start} — {day}"
        ]
        lines.append(self.tr("Выполнено", "Completed") + f" · {len(tasks)}")
        lines.extend("✓ " + t for (t,) in tasks)
        for period, label, count in (
            self.routine.week(day)[1]
            if days == 7
            else [
                (period, label, 1)
                for period in ("morning", "evening")
                for label in sorted(self.routine.done(day, period))
            ]
        ):
            lines.append(f"{self.title(period)} · {label} · {count}/{days}")
        entries = self.entries(day, days)
        for d, k, t in entries:
            if k not in ("expense", "remember", "idea", "content"):
                lines.append(f"{d[5:]} · {self.title(k)} · {t}")
        if any(k == "expense" for _, k, _ in entries):
            lines.append(self.finance(day, days))
        if any(k in LISTS["ideas"] for _, k, _ in entries):
            lines.extend(
                [
                    self.tr("Идеи и темы", "Ideas and content"),
                    self.listing(day, LISTS["ideas"], days),
                ]
            )
        if self.tasks():
            lines.extend([self.tr("В работе", "Open"), self.task_list()])
        return "\n".join(lines)

    def history(self):
        return [
            {"role": k, "content": v}
            for k, v in self.db.execute("SELECT role,body FROM history ORDER BY id")
        ]

    def clear(self):
        with self.db:
            self.db.execute("DELETE FROM history")

    def record(self, day, changes, turn=None):
        """Commit all validated changes and the conversation together or none."""
        if not isinstance(changes, list) or len(changes) > 20:
            raise ValueError("Invalid batch")
        receipts = []
        with self.db:
            for item in changes:
                if not isinstance(item, dict):
                    raise ValueError()
                op = item.get("kind")
                value = item.get("text", "")
                if not isinstance(value, str) or len(value) > 1200:
                    raise ValueError()
                value = value.strip()
                if op in ("edit", "done"):
                    n = item.get("id")
                    if type(n) is not int or not 0 < n < 2**63:
                        raise ValueError()
                    row = next((r for r in self.tasks() if r[0] == n), None)
                    if row is None:
                        raise ValueError()
                    if op == "done":
                        self.db.execute(
                            "UPDATE tasks SET finished=? WHERE id=?",
                            (day.isoformat(), n),
                        )
                        receipts.append("✓ " + self.task_text(row))
                        continue
                    value = value or row[1]
                if not value:
                    raise ValueError()
                if op in ("task", "edit"):
                    if len(value) > 400:
                        raise ValueError()
                    due = item.get("due", row[2] if op == "edit" else None) or None
                    priority = (
                        item.get("priority", row[3] if op == "edit" else None)
                        or "normal"
                    )
                    if due:
                        if not isinstance(due, str):
                            raise ValueError()
                        due = date.fromisoformat(due).isoformat()
                    if priority not in ("low", "normal", "high"):
                        raise ValueError()
                    if op == "task":
                        same = next(
                            (
                                r
                                for r in self.tasks()
                                if r[1].casefold() == value.casefold() and r[2] == due
                            ),
                            None,
                        )
                        if same:
                            receipts.append(
                                self.tr("Уже есть · ", "Already open · ")
                                + self.task_text(same)
                            )
                            continue
                        n = self.db.execute(
                            "INSERT INTO tasks(title) VALUES (?)", (value,)
                        ).lastrowid
                    else:
                        self.db.execute(
                            "UPDATE tasks SET title=? WHERE id=?", (value, n)
                        )
                    self.db.execute(
                        "INSERT OR REPLACE INTO detail VALUES (?,?,?)",
                        (n, due, priority),
                    )
                    receipts.append("• " + self.task_text((n, value, due, priority)))
                elif isinstance(op, str) and op in LABELS:
                    if op == "expense":
                        amount, code, item_text = expense(value)
                        value = f"{amount} {code} {item_text}"
                    self.db.execute(
                        "INSERT INTO journal(day,kind,body) VALUES (?,?,?)",
                        (day.isoformat(), op, value),
                    )
                    receipts.append(f"{self.title(op)} · {value}")
                else:
                    raise ValueError()
            if turn:
                text, reply = turn
                self.db.executemany(
                    "INSERT INTO history(role,body) VALUES (?,?)",
                    [("user", text), ("assistant", "\n".join([reply, *receipts]))],
                )
                self.db.execute(
                    "DELETE FROM history WHERE id NOT IN (SELECT id FROM history ORDER BY id DESC LIMIT 50)"
                )
        return "\n".join(receipts)

    def prune(self, allowed, now):
        with self.db:
            ids = tuple(allowed) + (0,)
            self.db.execute(
                "DELETE FROM inbox WHERE stamp<? OR source NOT IN ("
                + ",".join("?" for _ in ids)
                + ")",
                (now - 86400, *ids),
            )

    def capture(self, source, mid, stamp, text):
        with self.db:
            self.db.execute(
                "INSERT OR IGNORE INTO inbox VALUES(?,?,?,?)",
                (source, mid, stamp, text[:650]),
            )
            self.db.execute(
                "DELETE FROM inbox WHERE rowid NOT IN (SELECT rowid FROM inbox ORDER BY stamp DESC,rowid DESC LIMIT 100)"
            )

    def inbox(self, allowed, now):
        self.prune(allowed, now)
        return "\n".join(
            f"• {text}"
            for (text,) in self.db.execute(
                "SELECT body FROM inbox ORDER BY stamp DESC,rowid DESC LIMIT 20"
            )
        )
