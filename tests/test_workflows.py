import importlib.util
import unittest
from datetime import date, timedelta, datetime, timezone
from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock, patch
from test_bot import update
import assistant
from routine import Routine
from journal import Journal
from setup_local import DEFAULT, validate
from conversation import chat


def response(changes):
    return Obj(
        content=[
            Obj(
                type="tool_use",
                name="respond",
                input={"reply": "OK", "changes": changes},
            )
        ]
    )


class Workflows(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.db = Routine(":memory:")
        self.addCleanup(self.db.db.close)
        self.j = Journal(self.db)
        self.day = date(2026, 12, 16)
        self.c = dict(
            DEFAULT,
            token="123:" + "t" * 24,
            owner=101,
            schedule=True,
            expanded=True,
            workout_time="09:12",
            sources=[-202],
            anthropic="mock",
            model="mock",
            ai_chat=True,
        )
        self.app = assistant.build(validate(self.c), store=self.db)
        self.handle = self.app.handlers[0][1].callback
        self.send = AsyncMock()
        self.ctx = Obj(bot=Obj(send_message=self.send))

    def test_task_batch(self):
        self.j.record(
            self.day,
            [
                dict(kind="task", text="Tea"),
                dict(kind="task", text="tea"),
                dict(kind="task", text="Walk", priority="high", due="2026-12-19"),
            ],
        )
        self.assertEqual(len(self.db.pending()), 2)
        self.assertEqual(self.j.tasks()[0][1], "Walk")
        self.j.record(
            self.day, [dict(kind="edit", id=2, text="Hike"), dict(kind="done", id=1)]
        )
        self.assertEqual(self.j.tasks(), [(2, "Hike", "2026-12-19", "high")])

    def test_rollback(self):
        for bad in [
            dict(kind="done", id=77),
            dict(kind="task", text="a", due="yesterday"),
            dict(kind="send_mail", text="x"),
            dict(kind="expense", text="1.2"),
        ]:
            with self.assertRaises(ValueError):
                self.j.record(
                    self.day,
                    [dict(kind="task", text="B"), dict(kind="idea", text="A"), bad],
                    ("request", "reply"),
                )
            self.assertFalse(
                self.j.entries(self.day) or self.db.pending() or self.j.history()
            )

    def test_week(self):
        for n, value in [
            (0, "0.10 EUR bread"),
            (1, "0,2 EUR apples"),
            (6, "10 USD bus"),
            (7, "99 USD old"),
        ]:
            self.j.record(
                self.day - timedelta(days=n), [dict(kind="expense", text=value)]
            )
        self.j.record(
            self.day,
            [
                dict(kind=k, text=k + "!")
                for k in (
                    "idea",
                    "content",
                    "workout",
                    "morning",
                    "evening",
                    "mood",
                    "food",
                    "goal",
                    "gratitude",
                    "note",
                    "remember",
                )
            ],
        )
        review = self.j.report(self.day, 7)
        for s in (
            "0.30 EUR",
            "10 USD",
            "idea!",
            "content!",
            "mood!",
            "workout!",
            "morning!",
            "evening!",
            "goal!",
            "food!",
            "gratitude!",
            "note!",
        ):
            self.assertIn(s, review)
        self.assertNotIn("old", review)
        self.assertNotIn("remember!", review)
        self.assertNotIn("bus", self.j.report(self.day, 1))

    async def test_dialogue(self):
        for i in range(29):
            self.j.record(self.day, [], (str(i), "reply"))
        self.j.capture(0, 1, 10, "PRIVATE INBOX")
        with patch(
            "conversation.request",
            return_value=response(
                [dict(kind="task", text="Water"), dict(kind="idea", text="Walk")]
            ),
        ) as request:
            reply = await chat(self.c, self.j, self.day, "Plan")
            self.assertIn("Water", reply)
            self.assertIn("Walk", reply)
            self.assertNotIn("PRIVATE INBOX", str(request.await_args))
            self.assertEqual(len(request.await_args.kwargs["messages"]), 51)
        self.assertEqual(len(self.j.history()), 50)
        await self.handle(update(text="/forget"), self.ctx)
        self.assertFalse(self.j.history())
        self.assertTrue(self.db.pending())

    async def test_schedules(self):
        jobs = {j.data: j for j in self.app.job_queue.jobs()}
        self.assertEqual(set(jobs), {"workout", "sunday", "morning", "evening"})
        with (
            patch("integrations.digest", return_value="Google subject"),
            patch("conversation.reflect", return_value="Insight") as reflect,
        ):
            for k in ("morning", "evening", "workout", "sunday"):
                self.ctx.job = jobs[k]
                await jobs[k].callback(self.ctx)
            self.assertIn("Google subject", str(self.send.await_args_list))
            self.assertNotIn("Google subject", str(reflect.await_args_list))
            self.assertIn("Insight", str(self.send.await_args_list))

    async def test_forward_and_channel(self):
        feed = self.app.handlers[0][2].callback
        msg = Obj(
            text="/done 1",
            date=datetime.now(timezone.utc),
            message_id=8,
            chat=Obj(title="Test", id=-103),
        )
        await feed(Obj(effective_message=msg), self.ctx)
        self.assertFalse(self.j.inbox([-202], int(msg.date.timestamp())))
        msg.chat.id = -202
        await feed(Obj(effective_message=msg), self.ctx)
        self.send.assert_not_awaited()
        forward = update(text="forwarded")
        forward.message.forward_origin = True
        forward.message.message_id = 902
        self.db.add("Tea")
        with (
            patch("integrations.digest", return_value=""),
            patch("conversation.request") as api,
        ):
            await self.handle(forward, self.ctx)
            await self.handle(update(text="/digest"), self.ctx)
            api.assert_not_awaited()
        self.assertIn("forwarded", self.send.await_args.args[1])
        self.assertIn("/done 1", self.send.await_args.args[1])
        self.assertEqual(len(self.db.pending()), 1)
        self.assertNotIn("/done 1", self.j.inbox([], int(msg.date.timestamp())))
        self.assertFalse(self.j.inbox([], int(msg.date.timestamp()) + 86402))

    async def test_local_checkin(self):
        app = assistant.build(dict(self.c, ai_chat=False), store=self.db)
        with patch("conversation.request") as api:
            for text in [
                "/morning",
                "Go outside",
                "Task",
                "/expense 7 EUR bread",
                "/workout walk",
                "/summary",
            ]:
                await app.handlers[0][1].callback(update(text=text), self.ctx)
            api.assert_not_awaited()
        self.assertEqual(self.db.pending(), [(1, "Task")])
        for s in ["Go outside", "Task", "7 EUR", "walk"]:
            self.assertIn(s, self.send.await_args.args[1])

    @unittest.skipUnless(
        importlib.util.find_spec("openai"), "Optional voice dependency"
    )
    async def test_voice(self):
        self.c["openai"] = "mock"
        u = update(text=None)
        u.message.voice = Obj(
            duration=12,
            file_size=100,
            get_file=AsyncMock(return_value=Obj(download_to_drive=AsyncMock())),
        )
        with (
            patch("whisper_client.WhisperClient") as voice,
            patch(
                "conversation.request",
                return_value=response(
                    [dict(kind="task", text="Tea"), dict(kind="task", text="Walk")]
                ),
            ) as api,
        ):
            voice.return_value.transcribe = AsyncMock(return_value="Tea and walk")
            await self.handle(u, self.ctx)
            self.assertIn("Tea and walk", str(api.await_args))
            self.assertEqual(len(self.db.pending()), 2)

    async def test_custom_digest_and_roundup(self):
        app = assistant.build(
            dict(self.c, ideas_time="19:30", digest_time="08:15", ai_digest=True),
            store=self.db,
        )
        jobs = {j.data: j for j in app.job_queue.jobs()}
        self.assertIn("digest", jobs)
        self.assertIn("ideas", jobs)
        await self.handle(update(text="/idea Try swimming"), self.ctx)
        with (
            patch("integrations.digest", return_value="Subject"),
            patch("conversation.reflect", return_value="AI") as api,
        ):
            for k in ["morning", "digest", "ideas"]:
                self.ctx.job = jobs[k]
                await jobs[k].callback(self.ctx)
            api.assert_awaited_once()
            self.assertEqual(api.await_args.args[-1], "inbox")
            self.assertIn("Try swimming", self.send.await_args.args[1])
