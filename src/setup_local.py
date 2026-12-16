"""Local, interactive configuration. Secrets never travel through chat or CLI arguments."""

import json
import re
import sys
from getpass import getpass
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CONFIG = DATA / "settings.json"
DEFAULT = dict(
    language="en",
    zone="UTC",
    morning=[],
    evening=[],
    morning_time="07:00",
    evening_time="18:00",
    sunday_time="11:00",
    schedule=False,
)


def validate(c):
    if not re.fullmatch(r"[0-9]+:[\w-]{20,}", c.get("token", "")):
        raise ValueError("Check your BotFather token locally.")
    if c["language"] not in ("en", "ru"):
        raise ValueError("Choose en or ru.")
    ZoneInfo(c["zone"])
    for k in ("morning", "evening", "sunday"):
        if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", c[k + "_time"]):
            raise ValueError("Use HH:MM")
    for k in ("morning", "evening"):
        if len(c[k]) > 12 or any(len(x) > 45 or not x for x in c[k]):
            raise ValueError("Use up to 12 habits, each up to 45 characters.")
    if c.get("anthropic") and not c.get("model"):
        raise ValueError("Please set a model ID.")
    return c


def save(c):
    validate(c)
    DATA.mkdir(mode=0o700, exist_ok=True)
    tmp = CONFIG.with_suffix(".tmp")
    tmp.write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf8")
    tmp.chmod(0o600)
    tmp.replace(CONFIG)


def load():
    if not CONFIG.exists():
        raise SystemExit("Run python main.py setup in your own terminal first.")
    return validate(json.loads(CONFIG.read_text(encoding="utf8")))


def setup():
    if not sys.stdin.isatty():
        raise SystemExit("Open your own interactive terminal to enter secrets.")
    c = load() if CONFIG.exists() else DEFAULT.copy()
    print(
        "Local setup / Настройка на компьютере. Enter = keep / оставить. - = clear / очистить."
    )

    def ask(key, label, secret=False):
        old = c.get(key, "")
        prompt = label + (" [hidden] " if secret else f" [{old}] ")
        answer = (getpass(prompt) if secret else input(prompt)).strip()
        c[key] = "" if answer == "-" else answer or old

    old = c.get("token")
    ask("token", "New bot token / Токен нового бота", True)
    if c["token"] != old:
        c.pop("owner", None)
    ask("language", "Language / Язык (ru, en)")
    ask("zone", "Time zone / Часовой пояс (Europe/London, Asia/Dubai, …)")
    for key, label in (("morning", "Morning / Утро"), ("evening", "Evening / Вечер")):
        c[key] = ", ".join(c[key])
        ask(key, label + " · habits, comma-separated / привычки через запятую")
        c[key] = list(dict.fromkeys(s.strip() for s in c[key].split(",") if s.strip()))
    c["schedule"] = "y" if c["schedule"] else "n"
    ask(
        "schedule",
        "Daily check-ins + Sunday review / Чекины и итоги в воскресенье (y/n)",
    )
    c["schedule"] = c["schedule"].lower() in ("y", "да")
    if c["schedule"]:
        for k, label in (
            ("morning", "Morning / Утро"),
            ("evening", "Evening / Вечер"),
            ("sunday", "Sunday / Воскресенье"),
        ):
            ask(k + "_time", label + " HH:MM")
    if input(
        "Configure optional paid APIs / Подключить платные API? [y/N] "
    ).strip().lower() in ("y", "да"):
        ask("anthropic", "Anthropic API key for /plan", True)
        if c["anthropic"]:
            ask("model", "Claude model ID from your provider")
        ask("openai", "OpenAI API key for voice / Голосовые", True)
    try:
        save(c)
    except (ValueError, ZoneInfoNotFoundError) as e:
        raise SystemExit(f"Check your settings / Проверь настройки. {e}")
    print("Saved locally / Сохранено локально. Run / Запусти python main.py run")
