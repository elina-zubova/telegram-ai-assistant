"""Run in your own terminal. The demo has no Telegram or AI dependency."""

import argparse
import os
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from routine import Routine
from setup_local import load, setup


def demo():
    r = Routine(":memory:")
    day = date.today()
    n = r.add("Plan tomorrow")
    r.finish(n, day)
    r.tick(day, "morning", "Stretch")
    print("Offline demo / Демо без сети", r.week(day))
    from journal import Journal

    journal = Journal(r)
    journal.record(
        day,
        [
            {"kind": "idea", "text": "A walking meeting"},
            {"kind": "expense", "text": "4 EUR tea"},
        ],
    )
    print(journal.report(day, 7))
    r.db.close()


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("demo", "setup", "check", "run", "google"))
    parser.add_argument("account", choices=("personal", "work"), nargs="?")
    args = parser.parse_args()
    if args.action == "demo":
        demo()
    elif args.action == "setup":
        setup()
    elif args.action == "google":
        from integrations import connect

        connect(args.account or "personal")
    else:
        from assistant import build

        app = build(load(), pair=args.action == "run")
        if args.action == "check":
            print("Local configuration OK. No external requests made.")
        else:
            try:
                app.run_polling(
                    allowed_updates=["message", "channel_post", "callback_query"],
                    drop_pending_updates=False,
                )
            except Exception:
                raise SystemExit(
                    "Could not start. Check your token, network and other running copies."
                )
