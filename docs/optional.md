# Optional services · Дополнительные подключения

Stop the bot first. Install these dependencies in your project environment. On Windows use `.venv\Scripts\python.exe`.

Останови бота. Установи дополнительные зависимости в окружении проекта. На Windows замени путь к Python на `.venv\Scripts\python.exe`.

```sh
.venv/bin/python -m pip install -r requirements-optional.txt
.venv/bin/python main.py setup
```

## Voice and plans · Голосовые и план дня

Choose y for optional APIs. You can enable just one. Use your own keys in the hidden local prompts. Enter keeps the current setting. A dash removes a key. Providers may charge for API use. After setup, restart with `.venv/bin/python main.py run`.

- **OpenAI** receives every voice note you send the bot after activation. A note up to two minutes and 10 MB becomes one task if the transcript fits 400 characters. Local audio is temporary.
- **Anthropic** receives your open task titles only when you request /plan. Enter a text model ID available to your API account. The reply is a suggestion. It does not edit your calendar.

Выбери y для дополнительных API. Подключай только то, чем будешь пользоваться. Сервисы могут брать плату. Вводи ключи только в скрытые поля локального терминала. Enter оставляет настройку, дефис удаляет ключ. После настройки снова запусти бота.

- С ключом OpenAI каждое голосовое боту отправляется на расшифровку. До двух минут, 10 МБ и 400 символов в результате. Одно сообщение становится одной задачей. Временный файл удаляется.
- Для /plan укажи ключ Anthropic и доступное в аккаунте имя модели. По команде сервис получает названия открытых задач. Предложенный план можно обсудить самостоятельно. Бот не меняет календарь.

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

Send /digest. It sends up to five unread subjects per account and up to ten personal calendar events for today to your own Telegram chat. No mail contents go to AI. Disconnect by revoking access in the Google account and removing the corresponding local data/personal.json or data/work.json after stopping the bot.

Для личной почты и календаря включи Gmail API и Google Calendar API в Google Cloud. Настрой экран согласия, при необходимости добавь тестовых пользователей и создай OAuth-клиент для компьютера. Сохрани JSON как `data/google-client.json`. Выполни только нужную команду выше и выбери нужную учётную запись в браузере. Рабочую почту подключай только с разрешения на передачу тем писем в Telegram.

Команда /digest показывает до пяти тем непрочитанных писем на каждый ящик и до десяти событий личного календаря на сегодня. Доступ только для чтения. Почта не отправляется в ИИ. Чтобы отключить доступ, отзови его в аккаунте Google, останови бота и удали соответствующий файл personal.json или work.json из data.
