# Optional services · Дополнительные подключения

Stop the bot first. Install these dependencies in your project environment. On Windows use `.venv\Scripts\python.exe`.

Останови бота. Установи дополнительные зависимости в окружении проекта. На Windows замени путь к Python на `.venv\Scripts\python.exe`.

```sh
.venv/bin/python -m pip install -r requirements-optional.txt
.venv/bin/python main.py setup
```

## Voice, chat and summaries · Голосовые, диалог и сводки

Choose y for optional APIs. Use the hidden prompts for keys. Enter keeps a setting. A dash removes a key. To disable an existing connection, enter this section and remove its key or turn off the corresponding switch. Providers may charge for each request, including scheduled ones.

- OpenAI receives every direct voice note after activation. Limit two minutes and 10 MB. Local audio is temporary. Transcripts follow the same task or check-in flow as typed text.
- Anthropic needs a model ID with tool support. The key alone enables /plan for open task titles. Chat is a separate choice. It sends free text or transcripts, up to 50 prior conversation messages, open tasks, saved memories and a recent journal summary including expenses. It also adds commentary to scheduled reviews and /finance. Use /forget to clear local dialogue history. Journal entries, tasks, saved memory and Telegram messages remain.
- AI digest is independent. It sends digest text including connected email subjects, events and Telegram excerpts to Anthropic on /digest or the scheduled digest. It has no tools. Enable only with permission for every source. External text can be misleading. Check original messages before acting.

Выбери y для платных API. Ключи вводи в скрытые поля. Enter сохраняет значение. Чтобы отключить сервис, зайди в этот же раздел и удали ключ дефисом или выбери n у конкретной функции. Запросы по расписанию тоже могут быть платными.

- OpenAI получает голосовые, отправленные напрямую боту. Лимит — две минуты и 10 МБ. Временный файл удаляется. Дальше бот разбирает расшифровку как текст.
- Для Claude укажи ключ Anthropic и модель с поддержкой инструментов. Ключ открывает /plan по названиям текущих задач. Если включить диалог, сервис получит текст или расшифровку, до 50 последних сообщений диалога, задачи, сохранённые факты и недавние записи, включая расходы. Появятся комментарии в итогах дня, недели и /finance. /forget очищает локальный диалог. Дневник, задачи, память и чат в Telegram сохраняются.
- Пересказ сводки включается отдельно. При /digest и по расписанию Anthropic получит темы писем, события и фрагменты сообщений из подключённых источников. Включай только с разрешения на такую передачу. Пересказ может ошибаться, сверяй важное с оригиналом.

## Telegram

Forward text privately to include it in the digest. For automatic collection, ask the administrator's permission, add the bot to the selected group or channel and enter the permitted negative numeric IDs in setup, separated by commas. Forwarding a channel post that exposes its origin shows its source ID privately. Only new text and captions delivered to the bot are collected. [Telegram group privacy](https://core.telegram.org/bots/faq#what-messages-will-my-bot-get) limits what it receives. No login as a user, other private chats or backfill. The local inbox holds up to 100 excerpts of 650 characters. Startup, capture and digest prune entries older than 24 hours. The digest shows up to 20. Restart with the source removed to stop collection.

Перешли текст в личный чат с ботом. Для автоматического сбора с разрешения администратора добавь бота в группу или канал. В настройках укажи разрешённые отрицательные ID через запятую. Если переслать пост канала с видимым источником, бот подскажет его ID. Он видит только новые сообщения и подписи, которые доставляет Telegram. Личные переписки и архив недоступны. В локальной базе остаётся до 100 отрывков по 650 символов. При запуске, получении текста и сборке сводки удаляются записи старше суток. В сводке до 20 сообщений. Чтобы отключить источник, убери его ID и перезапусти бота.

## Google

Use accounts you are authorised to connect. Only connect a work account if its policies allow forwarding subjects to Telegram. [Google's Python quickstart](https://developers.google.com/workspace/gmail/api/quickstart/python) explains desktop OAuth.

1. Create a Google Cloud project, enable Gmail API and, for personal calendar use, Google Calendar API. Configure the consent screen and add the intended accounts as test users if required.
2. Create a desktop OAuth client. Download its JSON into the private folder created by setup as `data/google-client.json`.
3. Run only the commands for accounts you want. Select the correct account in the browser and review the read-only permissions. Keep credentials and browser URLs private.

```sh
.venv/bin/python main.py google personal
.venv/bin/python main.py google work
.venv/bin/python main.py run
```

Send /digest. It sends up to five unread subjects per account and up to ten personal calendar events for today to your own Telegram chat. Only enable AI digest with permission to share the subjects. Disconnect by revoking access in the Google account and removing the corresponding local data/personal.json or data/work.json after stopping the bot.

Для личной почты и календаря включи Gmail API и Google Calendar API в Google Cloud. Настрой экран согласия, при необходимости добавь тестовых пользователей и создай OAuth-клиент для компьютера. Сохрани JSON как `data/google-client.json`. Выполни только нужную команду выше и выбери нужную учётную запись в браузере. Рабочую почту подключай только с разрешения на передачу тем писем в Telegram.

Команда /digest показывает до пяти тем непрочитанных писем на каждый ящик и до десяти событий личного календаря на сегодня. Доступ только для чтения. Темы попадут в ИИ только при отдельно включённом пересказе сводки. Чтобы отключить доступ, отзови его в аккаунте Google, останови бота и удали соответствующий файл personal.json или work.json из data.
