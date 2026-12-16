# Your own Telegram assistant

[По-русски](docs/start-ru.md) · [Optional integrations](docs/optional.md) · [How I use mine](docs/my-routine.md)

My morning starts with a short check-in. My messages can wait a little longer. I built a Telegram assistant for my own routine, and this is the version you can set up around yours.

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

| In your private chat | What happens |
| --- | --- |
| Type a task or forward a short text | Save one task on your computer, up to 400 characters |
| /tasks · /done 1 | List open tasks or complete the one with that number |
| /morning · /evening | Tap through your own habits, with optional scheduled check-ins |
| /week | See completed tasks and habit counts over the last seven days, optionally on Sundays |
| Voice note, optional | OpenAI transcribes it into a single task |
| /plan, optional | Claude turns your open tasks into a suggested plan |
| /digest, optional | See unread email subjects from two accounts and today's personal calendar events |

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

On Windows, use `py -3.11 -m venv .venv` and replace `.venv/bin/python` with `.venv\Scripts\python.exe`. You can also download the ZIP, extract it and start in the project folder. The demo uses memory only. Two optional tests skip on a basic install.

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

Telegram handles your messages. Tasks, habit history and credentials stay in the local, unencrypted, Git-ignored `data/` folder. Use one clone per owner. Do not sync or share this folder. Changing the bot token does not clear the previous data. For a fresh start, stop the app and move the folder somewhere private. Optional services have [separate data flows](docs/optional.md).

This bot only receives messages you send it. It cannot read your other Telegram chats. My private routines, credentials and accounts stay separate. [See how my version differs](docs/my-routine.md).
