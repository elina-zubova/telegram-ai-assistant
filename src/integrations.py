"""Optional integrations called by commands or explicitly enabled routines."""

from datetime import datetime, time, timedelta
from setup_local import DATA


def scopes(account):
    items = ["https://www.googleapis.com/auth/gmail.readonly"]
    if account == "personal":
        items.append("https://www.googleapis.com/auth/calendar.events.readonly")
    return items


def connect(account):
    from google_auth_oauthlib.flow import InstalledAppFlow

    source = DATA / "google-client.json"
    if not source.is_file():
        raise SystemExit(
            "Place your desktop OAuth client in data/google-client.json first."
        )
    flow = InstalledAppFlow.from_client_secrets_file(str(source), scopes(account))
    creds = flow.run_local_server(
        port=0,
        prompt="select_account consent",
        authorization_prompt_message="Open your browser to grant read access.",
    )
    target = DATA / f"{account}.json"
    target.write_text(creds.to_json(), encoding="utf8")
    target.chmod(0o600)
    print("Connected locally.", account)


async def digest(day, zone):
    lines = []
    for account in ("personal", "work"):
        path = DATA / f"{account}.json"
        if not path.exists():
            continue
        from gmail_client import GmailClient

        client = GmailClient(str(path), account)
        client.scopes = scopes(account)
        headers = await client.fetch_recent(max_results=5)
        lines.append(account + " · Gmail")
        lines.extend("• " + h["subject"][:180] for h in headers)
        if account == "personal":
            from calendar_client import CalendarClient, format_event_short

            cal = CalendarClient(
                str(path), default_tz=str(zone), scopes=scopes(account)
            )
            begin = datetime.combine(day, time.min, zone)
            events = await cal.list_events(
                begin.isoformat(), (begin + timedelta(days=1)).isoformat(), 10
            )
            lines.append("Google Calendar")
            lines.extend("• " + format_event_short(e)[:180] for e in events)
    return "\n".join(lines)


async def plan(c, text):
    from anthropic import AsyncAnthropic

    async with AsyncAnthropic(api_key=c["anthropic"]) as client:
        reply = await client.messages.create(
            model=c["model"],
            max_tokens=900,
            system="Make a short daily plan from these tasks. Never claim you changed any account. Reply in "
            + c["language"],
            messages=[{"role": "user", "content": text}],
        )
        return "\n".join(block.text for block in reply.content if block.type == "text")
