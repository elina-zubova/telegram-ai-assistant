# Your own Telegram assistant

[По-русски](docs/start-ru.md) · [Optional integrations](docs/optional.md) · [How I use mine](docs/my-routine.md)

I tried a few assistants and habit trackers, then built my own in Telegram. I can talk through my day, keep an idea for later and come back to it on Sunday. You can use this code to build your own version.

**Start with Claude Code.** Open an empty workspace and paste this message.

```text
Help me set up my own Telegram assistant from https://github.com/elina-zubova/telegram-ai-assistant
Clone it into a new folder, read CLAUDE.md and follow it. Run the offline demo and tests.
Guide me through local setup one step at a time. Keep all tokens and pairing codes out of chat.
```

**Можно и на русском.**

```text
Помоги мне настроить своего ассистента в Telegram из https://github.com/elina-zubova/telegram-ai-assistant
Склонируй проект в новую папку, прочитай CLAUDE.md и следуй инструкции. Запусти демо и тесты.
Дальше проведи меня по шагам. Токен и код привязки я введу самостоятельно вне чата.
```

The core runs locally with Python and Telegram. It needs no paid AI key. Claude Code itself and optional providers may have their own charges. You can also install manually below.

## What your bot can do

With Claude chat enabled, you can write **“Pick up the parcel tomorrow, add a walk to my list and save a post idea about walking meetings.”** The bot can separate the tasks from the idea. Follow up with “Move the walk to Friday”. Voice notes use the same flow when transcription is on. You'll see a receipt for each change.

| When | What you can try |
| --- | --- |
| Morning | Tick off your own rituals in `/morning`. Choose a separate time for the day's digest. Connect a personal calendar, personal and work Gmail, and selected Telegram sources. |
| During the day | Tap to complete tasks in `/tasks`. Keep ideas, content topics, goals and notes. Log movement, meals, mood and gratitude. Optionally get a movement prompt Monday through Saturday. |
| Evening | Reflect in `/evening`. See completed tasks, habits, spending, journal entries and open work in `/summary`. |
| Sunday | Get a seven-day review in `/week` and schedule an idea roundup for later. With Claude chat, get an observation based on the week's entries. |
| Whenever you need it | `/expense 12 EUR lunch` records a purchase. `/spending` totals seven days by currency. `/finance` adds commentary if Claude chat is on. |

**Without AI** a plain message saves one task. Commands, reminders, journal entries, totals and reports work locally. Forwarded text goes to `/digest`. Automatic collection covers only new posts the bot receives in groups or channels you explicitly allow. Google access is read-only. [Commands and examples](docs/my-routine.md) · [Connect services](docs/optional.md)

## Manual setup

Use a private folder on your own computer and Python 3.11 or newer. On macOS or Linux run these commands in a terminal.

```sh
git clone https://github.com/elina-zubova/telegram-ai-assistant.git
cd telegram-ai-assistant
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py demo
.venv/bin/python -m unittest discover -s tests
```

On Windows, use `py -3.11 -m venv .venv` and replace `.venv/bin/python` with `.venv\Scripts\python.exe`. You can also download the ZIP, extract it and start in the project folder. The demo uses memory only. Provider-specific tests skip on a basic install.

1. In Telegram open [@BotFather](https://t.me/BotFather), send `/newbot` and follow [Telegram's instructions](https://core.telegram.org/bots/tutorial). Create a fresh bot for this project.
2. In your own terminal, in the project folder, run these one at a time.

```sh
.venv/bin/python main.py setup
.venv/bin/python main.py check
.venv/bin/python main.py run
```

3. Paste the token only into the hidden setup prompt. Pick a language, time zone such as Europe/London, and habits separated by commas. Enter keeps a setting, a single dash clears it. Leave paid APIs off on your first run. The check validates local settings only.
4. On the first run, privately send the entire `/start …` line printed in the terminal to your new bot. The first successful pairing locks it to that Telegram user. Keep the code private. Restart before pairing to get a fresh code.
5. Send a task, try `/tasks`, then complete it with `/done 1` if it has number 1. Use `/week` to see the result.

**Keep the terminal running and the computer awake.** Ctrl+C stops the bot. Start it again with the run command. To change settings, stop it, run setup again and restart. If Telegram stays silent, check that you opened the right private chat and only one copy is running. If a token leaks, revoke it in BotFather and run setup again.

## Where your data goes

Telegram handles your messages. The app stores tasks, journals, conversation history, digest excerpts and credentials in the local, unencrypted, Git-ignored `data/` folder. Use one clone per owner. Do not sync or share this folder. Changing the bot token does not clear the previous data. For a fresh start, stop the app and move the folder somewhere private. Optional services have [separate data flows](docs/optional.md).

Claude chat and AI summaries of connected sources have separate switches. Read the data-sharing details before enabling either, especially with a work account. [See how my version differs](docs/my-routine.md).
