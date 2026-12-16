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
import conversation
from journal import Journal, LABELS, LISTS
from time import time as timestamp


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
    journal = Journal(db, c["language"] == "ru")
    sources = c.get("sources", [])
    journal.prune(sources, int(timestamp()))
    ai = bool(c.get("anthropic") and c.get("ai_chat"))
    checkins = {}
    help_text = tr(
        "Пиши как обычно. В одном сообщении можно дать несколько задач и идей."
        if ai
        else "Напиши задачу. Для заметок и записей используй команды.",
        "Write naturally. You can share several tasks and ideas together."
        if ai
        else "Type a task. Use commands for journal entries.",
    ) + tr(
        """
/tasks · /done 1 — задачи
/morning · /evening — ритуалы и чекины
/digest — почта, календарь и Telegram
/plan — план в Claude
/summary · /week — день и неделя
/idea · /content + текст — идея или тема для блога
/ideas · /note · /notes — подборка, заметка и список
/goal · /goals — добавить цель и посмотреть цели
/workout · /food · /mood · /gratitude + текст — дневник
/expense 12 EUR обед · /spending · /finance — расходы за неделю
/remember + текст · /memory — сохранить и прочитать
/forget — очистить историю диалога
/cancel — выйти из чекина""",
        """
/tasks · /done 1 — tasks
/morning · /evening — habits and check-ins
/digest — mail, calendar and Telegram
/plan — Claude plan
/summary · /week — daily and weekly review
/idea · /content + text — idea or content topic
/ideas · /note · /notes — roundup, note and list
/goal · /goals — add and list goals
/workout · /food · /mood · /gratitude + text — journal
/expense 12 EUR lunch · /spending · /finance — weekly spending
/remember + text · /memory — save and read
/forget — clear conversation history
/cancel — leave a check-in""",
    )

    async def send(bot, text, markup=None):
        for start in range(0, len(text), 3500):
            await bot.send_message(
                c["owner"],
                text[start : start + 3500],
                reply_markup=markup if start + 3500 >= len(text) else None,
                disable_web_page_preview=True,
            )

    async def insight(text, mode):
        enabled = c.get("ai_digest") if mode == "inbox" else ai
        if not text or not enabled or not c.get("anthropic"):
            return text
        try:
            note = await conversation.reflect(c, text, mode)
        except Exception:
            note = tr("Комментарий Claude недоступен.", "Claude review unavailable.")
        return text + "\n\n" + note

    async def digest():
        try:
            google = await integrations.digest(today(), zone)
        except Exception:
            google = tr("Проверь подключение Google.", "Check your Google connection.")
        inbox = journal.inbox(sources, int(timestamp()))
        text = "\n\n".join(
            filter(None, [google, ("Telegram · 24h\n" + inbox) if inbox else ""])
        )
        return (
            await insight(text, "inbox")
            if text
            else tr(
                "Пока пусто. Перешли сообщение или подключи Google.",
                "Nothing yet. Forward a message or connect Google.",
            )
        )

    def task_buttons():
        return (
            InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            "✓ " + str(n) + ". " + title[:42], callback_data=f"done:{n}"
                        )
                    ]
                    for n, title, *_ in journal.tasks()[:8]
                ]
            )
            if journal.tasks()
            else None
        )

    async def routine(bot, period, automatic=False):
        day = today()
        if period == "digest":
            return await send(bot, await digest())
        if period == "ideas":
            return await send(
                bot,
                tr("Идеи за неделю", "Ideas this week")
                + "\n"
                + journal.listing(day, LISTS["ideas"], 7),
            )
        if period in ("sunday", "summary"):
            week = period == "sunday"
            report = journal.report(day, 7 if week else 1)
            await send(bot, await insight(report, "week" if week else "summary"))
            return
        if period == "workout":
            return await send(
                bot,
                tr(
                    "Как сегодня с движением? Можно записать даже прогулку. /workout прогулка",
                    "How did you move today? A walk counts. Try /workout walk",
                ),
            )
        prompt = (
            tr("Что для тебя сегодня самое важное?", "What matters most today?")
            if period == "morning"
            else tr(
                "Что из сегодняшнего дня хочется запомнить?",
                "What would you like to remember about today?",
            )
        )
        markup = checkin(c, db, day, period)
        tip = (
            tr("Ответь через /", "Reply with /")
            + period
            + tr(" и текст.", " followed by your reflection.")
        )
        if not automatic:
            checkins["next"] = (period, day, timestamp() + 900)
            tip = tr(
                "Следующее сообщение в течение 15 минут будет ответом. /cancel — выйти.",
                "Your next message within 15 minutes is a check-in. /cancel to exit.",
            )
        await send(bot, journal.title(period) + " · " + prompt + "\n" + tip, markup)
        if automatic and c.get("expanded"):
            if period == "morning":
                if not c.get("digest_time"):
                    await send(bot, await digest())
                if journal.tasks():
                    await send(
                        bot,
                        await insight(journal.task_list(), "morning"),
                        task_buttons(),
                    )
            else:
                await routine(bot, "summary", True)

    async def scheduled(ctx):
        if c.get("owner"):
            await routine(ctx.bot, ctx.job.data, True)

    async def receive(update, ctx):
        m = update.effective_message
        if not c.get("owner") or not m or m.chat.id not in sources:
            return
        body = m.text or m.caption
        now = int(timestamp())
        if body and m.date.timestamp() >= now - 86400:
            journal.prune(sources, now)
            journal.capture(
                m.chat.id,
                m.message_id,
                int(m.date.timestamp()),
                (m.chat.title or "Telegram") + " · " + body,
            )

    async def callback(update, ctx):
        if not permitted(c, update):
            return
        q = update.callback_query
        if isinstance(q.data, str) and q.data.startswith("done:"):
            n = q.data[5:]
            ok = (
                n.isascii()
                and n.isdigit()
                and len(n) < 16
                and db.finish(int(n), today())
            )
            await q.answer("✓" if ok else tr("Уже закрыто", "Already closed"))
            if ok:
                await q.edit_message_reply_markup(task_buttons())
            return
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
        if m.forward_origin:
            origin = getattr(m.forward_origin, "chat", None)
            if origin and origin.id < 0:
                await send(
                    ctx.bot,
                    tr("ID источника для настройки · ", "Source ID for setup · ")
                    + str(origin.id),
                )
            body = text or getattr(m, "caption", None)
            if body:
                now = int(timestamp())
                journal.prune(sources, now)
                journal.capture(0, m.message_id, now, body)
            return await send(
                ctx.bot,
                tr("В сводке /digest", "Added to /digest")
                if body
                else tr("Перешли текст.", "Forward text only."),
            )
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
        if m.voice:
            action = ""
        if action in ("/morning", "/evening") and not arg:
            return await routine(ctx.bot, action[1:])
        if action in ("/week", "/summary"):
            return await routine(ctx.bot, "sunday" if action == "/week" else "summary")
        if action == "/tasks":
            return await send(ctx.bot, journal.task_list(), task_buttons())
        if action in ("/forget", "/cancel"):
            checkins.clear()
            if action == "/forget":
                journal.clear()
            reply = (
                tr(
                    "История диалога очищена. Задачи, память и дневник сохранены.",
                    "Chat history cleared. Tasks, memories and journal kept.",
                )
                if action == "/forget"
                else "✓"
            )
        elif action in ("/spending", "/finance"):
            reply = journal.finance(today())
            if action == "/finance" and journal.entries(today(), 7, ["expense"]):
                reply = await insight(reply, "finance")
        elif action.startswith("/") and action[1:] in LISTS:
            reply = journal.listing(today(), LISTS[action[1:]])
        elif action.startswith("/") and action[1:] in LABELS:
            kind = action[1:]
            if kind in ("morning", "evening"):
                checkins.clear()
            try:
                reply = journal.record(today(), [{"kind": kind, "text": arg}])
            except ValueError:
                reply = (
                    "/expense 12 EUR " + tr("обед", "lunch")
                    if kind == "expense"
                    else action
                    + tr(
                        " и текст до 1200 символов",
                        " followed by text up to 1200 characters",
                    )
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
            reply = await digest()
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
        elif text and len(text) <= 6000:
            period, day, until = checkins.get("next", (None, None, 0))
            if day != today() or timestamp() >= until:
                period = None
            if ai:
                try:
                    reply = await conversation.chat(c, journal, today(), text, period)
                except (ValueError, TypeError):
                    return await send(
                        ctx.bot,
                        tr(
                            "Не удалось разобрать ответ. Ничего не записано. Попробуй короче.",
                            "Invalid response. Nothing saved. Try a shorter message.",
                        ),
                    )
            else:
                try:
                    reply = journal.record(
                        today(), [{"kind": period or "task", "text": text}]
                    )
                except ValueError:
                    return await send(
                        ctx.bot,
                        tr(
                            "До 400 символов для задачи и 1200 для дневника.",
                            "Use up to 400 characters for tasks and 1200 for entries.",
                        ),
                    )
            checkins.clear()
        else:
            reply = tr("Напиши текст до 6000 символов.", "Send up to 6000 characters.")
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
            filters.ChatType.PRIVATE
            & (filters.TEXT | filters.VOICE | filters.FORWARDED),
            handle,
        )
    )
    if sources:
        app.add_handler(
            MessageHandler(
                (filters.ChatType.GROUPS | filters.ChatType.CHANNEL)
                & filters.Chat(chat_id=sources),
                receive,
            )
        )
    if c["schedule"]:
        if c.get("expanded"):
            for name, days in [("ideas", (0,)), ("digest", tuple(range(7)))]:
                if c.get(name + "_time"):
                    app.job_queue.run_daily(
                        scheduled,
                        time.fromisoformat(c[name + "_time"]).replace(tzinfo=zone),
                        days=days,
                        data=name,
                    )
        if c.get("workout_time"):
            app.job_queue.run_daily(
                scheduled,
                time.fromisoformat(c["workout_time"]).replace(tzinfo=zone),
                days=(1, 2, 3, 4, 5, 6),
                data="workout",
            )
        for period in ("morning", "evening", "sunday"):
            if period != "sunday" and not c[period] and not c.get("expanded"):
                continue
            at = time.fromisoformat(c[period + "_time"]).replace(tzinfo=zone)
            app.job_queue.run_daily(
                scheduled,
                at,
                days=(0,) if period == "sunday" else tuple(range(7)),
                data=period,
            )
    return app
