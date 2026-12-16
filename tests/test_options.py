import unittest
import importlib.util
from types import SimpleNamespace as Item
from unittest.mock import patch, AsyncMock
import main  # noqa: F401  Registers the same source directory as the CLI.
import integrations as api
from datetime import date
from zoneinfo import ZoneInfo


class TestOptional(unittest.IsolatedAsyncioTestCase):
    @unittest.skipUnless(
        importlib.util.find_spec("googleapiclient"), "Optional Google dependencies"
    )
    async def test_digest(self):
        with (
            patch("pathlib.Path.exists", return_value=True),
            patch(
                "gmail_client.GmailClient.fetch_recent",
                new_callable=AsyncMock,
                return_value=[{"subject": "title", "snippet": "omit"}],
            ),
            patch(
                "calendar_client.CalendarClient.list_events",
                new_callable=AsyncMock,
                return_value=[{"summary": "check", "start": {"date": "2026-12-16"}}],
            ),
        ):
            digest = await api.digest(date.today(), ZoneInfo("UTC"))
            self.assertIn("check", digest)
            self.assertEqual(digest.count("title"), 2)
            self.assertNotIn("omit", digest)

    @unittest.skipUnless(
        importlib.util.find_spec("anthropic"), "Optional Anthropic dependency"
    )
    async def test_plan(self):
        with patch("anthropic.AsyncAnthropic") as sdk:
            create = AsyncMock(
                return_value=Item(content=[Item(type="text", text="OK")])
            )
            sdk.return_value.__aenter__.return_value.messages.create = create
            result = await api.plan(
                dict(anthropic="test", model="test", language="en"), "Test"
            )
            self.assertEqual(result, "OK")
            self.assertEqual(
                create.await_args.kwargs["messages"],
                [{"role": "user", "content": "Test"}],
            )
