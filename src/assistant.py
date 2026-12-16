"""One Telegram account, one private chat. No automatic access to other chats."""

import hashlib
import hmac
import logging
import secrets
import sys
import tempfile
from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CallbackQueryHandler, MessageHandler, filters
from routine import Routine
from setup_local import DATA, save
import integrations


def permitted(c, update):
    user, chat = update.effective_user, update.effective_chat
    return bool(
        user
        and chat
        and chat.type == "private"
        and user.id == chat.id == c.get("owner")
    )


def pair_owner(c, update, code):
    chat, user = update.effective_chat, update.effective_user
    if (
        not code
        or c.get("owner")
        or not chat
        or not user
        or chat.type != "private"
        or chat.id != user.id
    ):
        return False
    if not hmac.compare_digest(
        (update.message.text or "").encode(), ("/start " + code).encode()
    ):
        return False
    save({**c, "owner": user.id})
    c["owner"] = user.id
    return True


def checkin(c, db, day, period):
    done = db.done(day, period)
    buttons = []
    for n, label in enumerate(c[period]):
        ref = hashlib.sha256(label.encode()).hexdigest()[:8]
        buttons.append(
            [
                InlineKeyboardButton(
                    ("✓ " if label in done else "○ ") + label,
                    callback_data=f"{day}:{period}:{n}:{ref}",
                )
            ]
        )
    return InlineKeyboardMarkup(buttons) if buttons else None


def tick(c, db, day, data):
    try:
        stamp, period, n, ref = data.split(":")
        if (
            stamp != str(day)
            or period not in ("morning", "evening")
            or not n.isdecimal()
        ):
            return False
        label = c[period][int(n)]
        if hashlib.sha256(label.encode()).hexdigest()[:8] != ref:
            return False
    except (IndexError, ValueError, AttributeError):
        return False
    db.tick(day, period, label)
    return True


def summary(c, db, day):
    tasks, counts = db.week(day)
    ru = c["language"] == "ru"
    lines = [
        ("За 7 дней выполнено" if ru else "Completed in 7 days") + f" · {len(tasks)}"
    ]
    lines.extend("✓ " + title for title in tasks)
    for period, label, count in counts:
        title = {"morning": "Утро", "evening": "Вечер"}[period] if ru else period
        lines.append(f"{title} · {label} · {count}/7")
    lines.append(
        "Что хочется повторить на следующей неделе?"
        if ru
        else "What would you like to repeat next week?"
    )
    return "\n".join(lines)


def build(c, pair=False, store=None):
    # Telegram network errors can contain tokens in URLs. Keep SDK diagnostics private.
    for name in ("telegram", "httpx", "httpcore", "apscheduler", "openai", "anthropic"):
        logging.getLogger(name).setLevel(logging.CRITICAL)
    zone = ZoneInfo(c["zone"])

    def today():
        return datetime.now(zone).date()

    def tr(ru, en):
        return ru if c["language"] == "ru" else en

    app = Application.builder().token(c["token"]).build()
    db = store if store is not None else Routine(DATA / "routine.sqlite")
    code = None
    if not c.get("owner") and pair:
        if not sys.stdout.isatty():
            raise SystemExit("First launch requires your own interactive terminal.")
        code = secrets.token_hex(10)
        print(
            "Send privately to your bot / Отправь своему боту в личном чате\n/start "
            + code
        )
    help_text = tr(
        "Напиши задачу или перешли текст.\n/tasks — список\n/done 1 — завершить задачу №1\n/morning · /evening — ритуалы\n/week — итоги\n/digest — почта и календарь (Google)\n/plan — план по задачам (Claude)",
        "Type a task or forward text.\n/tasks — open tasks\n/done 1 — complete task 1\n/morning · /evening — habits\n/week — review\n/digest — mail and calendar (Google)\n/plan — plan from tasks (Claude)",
    )

    async def send(bot, text, markup=None):
        for start in range(0, len(text), 3500):
            await bot.send_message(
                c["owner"],
                text[start : start + 3500],
                reply_markup=markup,
                disable_web_page_preview=True,
            )

    async def routine(bot, period):
        if period == "sunday":
            return await send(bot, summary(c, db, today()))
        message = (
            tr("Утро", "Morning") if period == "morning" else tr("Вечер", "Evening")
        )
        markup = checkin(c, db, today(), period)
        await send(
            bot,
            message + " · " + tr("Что получилось?", "How did it go?")
            if markup
            else tr(
                "Добавь привычки через python main.py setup",
                "Add habits with python main.py setup",
            ),
            markup,
        )

    async def scheduled(ctx):
        if c.get("owner"):
            await routine(ctx.bot, ctx.job.data)

    async def callback(update, ctx):
        if not permitted(c, update):
            return
        q = update.callback_query
        if not tick(c, db, today(), q.data):
            return await q.answer(tr("Открой сегодняшний список", "Open today's list"))
        await q.answer("✓")
        markup = checkin(c, db, today(), q.data.split(":")[1])
        if q.message.reply_markup != markup:
            await q.edit_message_reply_markup(markup)

    async def handle(update, ctx):
        nonlocal code
        m = update.message
        if not m:
            return
        if not permitted(c, update):
            if not pair_owner(c, update, code):
                return
            code = None
            return await send(ctx.bot, help_text)
        text = (m.text or "").strip()
        if m.voice:
            if not c.get("openai"):
                return await send(
                    ctx.bot,
                    tr(
                        "Голосовые выключены. Пока можно написать текст.",
                        "Voice is off. You can type a task.",
                    ),
                )
            if m.voice.duration > 120 or (m.voice.file_size or 0) > 10_000_000:
                return await send(
                    ctx.bot, tr("До 2 минут и 10 МБ.", "Up to 2 minutes and 10 MB.")
                )
            from whisper_client import WhisperClient

            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "note.ogg"
                await (await m.voice.get_file()).download_to_drive(path)
                text = (await WhisperClient(c["openai"]).transcribe(path)).strip()
        action, arg = (text.split(maxsplit=1) + [""])[:2] if text else ("", "")
        if m.voice or m.forward_origin:
            action = ""
        if action in ("/morning", "/evening", "/week"):
            return await routine(ctx.bot, "sunday" if action == "/week" else action[1:])
        if action == "/tasks":
            reply = "\n".join(f"{n}. {t}" for n, t in db.pending()) or tr(
                "Все задачи закрыты.", "No open tasks."
            )
        elif action == "/done":
            ok = (
                arg.isascii()
                and arg.isdigit()
                and len(arg) < 16
                and db.finish(int(arg), today())
            )
            reply = (
                "✓"
                if ok
                else tr("Выбери номер из /tasks", "Choose a number from /tasks")
            )
        elif action == "/digest":
            reply = await integrations.digest(today(), zone) or tr(
                "Сначала подключи Google.", "Connect Google first."
            )
        elif action == "/plan":
            tasks = "\n".join(t for _, t in db.pending())
            if not c.get("anthropic"):
                reply = tr(
                    "Claude выключен. Открой /tasks.", "Claude is off. Try /tasks."
                )
            elif len(tasks) > 12000:
                reply = tr(
                    "Сначала сократи список задач.", "Shorten your task list first."
                )
            else:
                reply = (
                    await integrations.plan(c, tasks)
                    if tasks
                    else tr("Добавь задачу.", "Add a task.")
                )
        elif action.startswith("/"):
            reply = help_text
        elif 0 < len(text) <= 400:
            reply = f"✓ {db.add(text)}. {text}"
        else:
            reply = tr(
                "Одна задача до 400 символов.",
                "Send a single task of up to 400 characters.",
            )
        await send(ctx.bot, reply)

    async def error(update, ctx):
        if update and permitted(c, update):
            await send(
                ctx.bot,
                tr(
                    "Не получилось. Проверь подключение и настройки.",
                    "That failed. Check your connection and settings.",
                ),
            )

    app.add_error_handler(error)
    app.add_handler(CallbackQueryHandler(callback))
    app.add_handler(
        MessageHandler(
            filters.ChatType.PRIVATE & (filters.TEXT | filters.VOICE), handle
        )
    )
    if c["schedule"]:
        for period in ("morning", "evening", "sunday"):
            if period != "sunday" and not c[period]:
                continue
            at = time.fromisoformat(c[period + "_time"]).replace(tzinfo=zone)
            app.job_queue.run_daily(
                scheduled,
                at,
                days=(0,) if period == "sunday" else tuple(range(7)),
                data=period,
            )
    return app
