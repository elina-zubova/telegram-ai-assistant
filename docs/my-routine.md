# How I use mine

I built the first version around things I already did every day. Here’s the part worth borrowing. Decide when you want to hear from your bot, and what can wait.

| When | My own setup | In the shared version |
| --- | --- | --- |
| Morning | My routine comes first. Later I get a digest of two inboxes, Telegram chats and channels. | Schedule a checklist. Use /digest for Google if connected. Forward individual Telegram messages yourself. |
| On the go | I leave voice notes for tasks, dates and plans. | One short voice note becomes one task with transcription enabled. Use /plan for a suggested plan. |
| Evening | Evening rituals, a training check-in and a look back at the day. | Evening checklist and your task list. |
| Sunday | A weekly insight, then a roundup of ideas for my blog. | Seven days of completed tasks and habit counts, plus a question to reflect on. |

My private version also has a financial review on demand. The shared version has no access to my data or your finances. It does not automatically read other Telegram chats, send email or edit your calendar.

## Как устроен мой день

Утром я отмечаю привычки. Только потом приходит сводка из личной и рабочей почты, чатов и каналов в Telegram. В течение дня я надиктовываю задачи, сверяюсь с календарём. Вечером отмечаю ритуалы и подвожу итоги. В воскресенье получаю наблюдение за неделю и подборку идей для блога. Финансы разбираю по запросу.

В открытой версии есть задачи, расписание, утренний и вечерний списки и итоги за семь дней. Голосовые, планирование и Google подключаются отдельно. Сообщения из других чатов можно переслать боту вручную. Личные интеграции, финансовый разбор и автоматический сбор сообщений из других чатов в эту версию не входят.

## For developers

The entry point is [main.py](../main.py). [Telegram handlers](../src/assistant.py) use [SQLite](../src/routine.py) and [optional integrations](../src/integrations.py). The original [Claude tool loop](../src/claude_client.py) remains a reference for developers. The running assistant uses a text-only planning request. It does not expose the sample tool definitions or the draft and calendar write methods to the model.
