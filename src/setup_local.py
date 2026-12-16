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
    if any(type(i) is not int or not -(2**63) < i < 0 for i in c.get("sources", [])):
        raise ValueError("Use negative group or channel IDs")
    for key in ("workout_time", "digest_time", "ideas_time"):
        if c.get(key) and not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", c[key]):
            raise ValueError("Use HH:MM")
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

    def toggle(k, label):
        c[k] = "y" if c.get(k) else "n"
        ask(k, label + " (y/n)")
        c[k] = c[k].lower() in ("y", "да")

    if c["schedule"]:
        toggle(
            "expanded", "Morning digest + evening review / Сводка утром и итоги вечером"
        )
        if c["expanded"]:
            ask(
                "digest_time",
                "Separate daily digest time, optional / Отдельное время утренней сводки, HH:MM",
            )
            ask(
                "ideas_time",
                "Optional Sunday idea roundup / Идеи для блога по воскресеньям, HH:MM",
            )
        ask("workout_time", "Optional movement prompt Mon–Sat / Движение пн–сб, HH:MM")
        for k, label in (
            ("morning", "Morning / Утро"),
            ("evening", "Evening / Вечер"),
            ("sunday", "Sunday / Воскресенье"),
        ):
            ask(k + "_time", label + " HH:MM")
    c["sources"] = ", ".join(map(str, c.get("sources", [])))
    ask(
        "sources",
        "Optional permitted group/channel IDs for digest, separated by commas / ID разрешённых групп и каналов через запятую",
    )
    try:
        c["sources"] = list(
            dict.fromkeys(int(x.strip()) for x in c["sources"].split(",") if x.strip())
        )
    except ValueError:
        raise SystemExit("Use numeric IDs only / Нужны числовые ID")
    if input(
        "Configure optional paid APIs / Подключить платные API? [y/N] "
    ).strip().lower() in ("y", "да"):
        ask("anthropic", "Anthropic API key for /plan", True)
        if c["anthropic"]:
            ask("model", "Claude model ID from your provider")
            toggle(
                "ai_chat",
                "Send chat, last 50 messages, tasks, memories and journal incl. expenses to Claude for conversation and reviews / Передавать Claude сообщения, историю, задачи и дневник с расходами для диалога и итогов",
            )
            toggle(
                "ai_digest",
                "Send digest incl. mail subjects, calendar, Telegram excerpts to Claude / Отправлять сводку с темами писем, событиями и сообщениями Telegram в Claude",
            )
        else:
            c["ai_chat"] = c["ai_digest"] = False
        ask("openai", "OpenAI API key for voice / Голосовые", True)
    try:
        save(c)
    except (ValueError, ZoneInfoNotFoundError) as e:
        raise SystemExit(f"Check your settings / Проверь настройки. {e}")
    print("Saved locally / Сохранено локально. Run / Запусти python main.py run")
