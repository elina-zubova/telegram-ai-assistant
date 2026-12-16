# A day with the assistant · Один день с ассистентом

I set up my morning habits first and my inbox digest later. You can choose both times in setup. Turn on extended reminders for the automatic digest and evening review. A blank digest time attaches it to the morning check-in. Set a separate Sunday time if you want an extra roundup of ideas. All times use your local zone.

Я начинаю утро с ритуалов, а сводку читаю позже. В настройках можно выбрать оба времени. Если включить расширенные напоминания и пропустить отдельное время сводки, она придёт сразу после утреннего списка. Для дополнительной воскресной подборки идей укажи время отдельно.

| Try in the private chat | What happens | Что получится |
| --- | --- | --- |
| /morning · /evening | Tap habits. The next plain message within 15 minutes is a check-in. /cancel exits. For scheduled prompts use /morning or /evening followed by text. | Отметь привычки. После ручного запуска следующий ответ в течение 15 минут относится к чекину. Для выхода есть /cancel. После автоматического напоминания пиши команду и текст вместе. |
| /tasks · /done 1 · /plan | List open tasks, finish by number or ask Claude for a plan. | Задачи, отметка по номеру и план дня с Claude. |
| /digest | Read connected sources and privately forwarded excerpts. | Сводка подключённых источников и пересланных текстов. |
| /idea Walk and talk · /content Travel checklist · /ideas | Save ideas and content topics. List recent entries. | Запиши идею или тему для блога. Открой подборку. |
| /goal Swim · /goals · /note Tea · /notes | Add and list goals or notes. | Цели и заметки. |
| /workout Walk · /food Lunch · /mood Calm · /gratitude Friends | Record movement, meals, mood and gratitude. | Движение, питание, настроение и благодарности. |
| /expense 12 EUR lunch · /spending · /finance | See seven days of manual entries and totals. Optional Claude commentary with /finance. | Суммы за неделю по валютам. С Claude в /finance появится разбор. |
| /summary · /week | Review today or the last seven local dates. | Итоги дня или семи дней, включая сегодня. |
| /remember I like mornings · /memory · /forget | Save a preference, list saved memories or clear chat context only. | Запомнить факт, показать память или очистить только диалог с ИИ. |

**What stays separate.** The shared bot starts empty. It only collects permitted Telegram updates. Google is read-only. My personal chat history, calendar editing, account-specific workflows, files and private instructions stay out of the project. Spending uses your own entries. There is no bank connection.

**Что остаётся у меня.** В открытой версии нет моих данных, личных инструкций и подключений. Бот получает только разрешённые обновления Telegram. В Google доступ только для чтения. Расходы ты вносишь самостоятельно. Банк и личные таблицы не подключены.

Developers can follow the [handlers](../src/assistant.py), [structured conversation](../src/conversation.py) and [local journal](../src/journal.py). The separate legacy Claude client is a reference only.
