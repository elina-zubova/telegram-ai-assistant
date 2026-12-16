import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace as Item
from unittest.mock import AsyncMock, patch
import main
import assistant as bot
import setup_local as setup
from integrations import scopes


def update(uid=101, text="/start", kind="private"):
    return Item(
        effective_chat=Item(id=uid, type=kind),
        effective_user=Item(id=uid),
        message=Item(text=text, voice=None, forward_origin=None),
    )


class TestLocal(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.c = dict(
            setup.DEFAULT,
            token="123:" + ("t" * 24),
            morning=["Tea"],
            evening=["Read"],
            schedule=True,
        )
        self.db = main.Routine(":memory:")
        self.addCleanup(self.db.db.close)
        self.day = date(2026, 12, 16)

    def test_pairing(self):
        with patch.object(bot, "save") as save:
            for req in [
                update(),
                update(text="/start x", kind="group"),
                update(text="текст"),
            ]:
                self.assertFalse(bot.pair_owner(self.c, req, "x"))
            self.assertTrue(bot.pair_owner(self.c, update(text="/start x"), "x"))
            self.assertFalse(bot.pair_owner(self.c, update(102, "/start x"), "x"))
            self.assertFalse(bot.permitted(self.c, update(102)))
            self.assertFalse(bot.permitted(self.c, update(kind="group")))
            self.assertTrue(bot.permitted(self.c, update()))
            save.assert_called_once()

    def test_setup_and_update(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "data"
            with (
                patch.object(setup, "DATA", target),
                patch.object(setup, "CONFIG", target / "settings.json"),
            ):
                setup.save(self.c)
                self.assertEqual(setup.load(), self.c)
                with self.assertRaises(ValueError):
                    setup.save(dict(self.c, morning_time="24:20"))
                self.assertEqual(setup.load(), self.c)

    def test_habits(self):
        cb = (
            bot.checkin(self.c, self.db, self.day, "morning")
            .inline_keyboard[0][0]
            .callback_data
        )
        for _ in range(2):
            self.assertTrue(bot.tick(self.c, self.db, self.day, cb))
        self.assertFalse(bot.tick(self.c, self.db, self.day + timedelta(1), cb))
        self.assertFalse(
            bot.tick(dict(self.c, morning=["changed"]), self.db, self.day, cb)
        )
        self.assertEqual(self.db.week(self.day)[1], [("morning", "Tea", 1)])

    def test_window(self):
        for n in (0, 6, 7):
            task = self.db.add(str(n))
            self.assertTrue(self.db.finish(task, self.day - timedelta(n)))
            self.assertFalse(self.db.finish(task, self.day))
        self.assertEqual(self.db.week(self.day)[0], ["0", "6"])
        self.assertFalse(self.db.pending())

    async def test_offline_handlers(self):
        self.c["owner"] = 101
        app = bot.build(self.c, store=self.db)
        self.assertEqual(len(app.job_queue.jobs()), 3)
        handler = app.handlers[0][1].callback
        ctx = Item(bot=Item(send_message=AsyncMock()))
        await handler(update(102, "unexpected"), ctx)
        ctx.bot.send_message.assert_not_awaited()
        for text in (
            "/start",
            "Task",
            "/tasks",
            "/plan",
            "/morning",
            "/evening",
            "/done 1",
            "/week",
        ):
            await handler(update(text=text), ctx)
        self.assertEqual(ctx.bot.send_message.await_count, 8)
        self.assertIn("Task", ctx.bot.send_message.await_args.args[1])
        self.assertEqual(self.db.pending(), [])

    def test_local_google(self):
        self.assertEqual(len(scopes("work")), 1)
        self.assertTrue(
            all(s.endswith(".readonly") for s in scopes("personal") + scopes("work"))
        )
