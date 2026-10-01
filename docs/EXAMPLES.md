# Как пользоваться после настройки

Команды запускает агент установленным интерпретатором и с точным alias. Ниже `PY` означает абсолютный путь к `.venv/bin/python` (Windows — `.venv\Scripts\python.exe`), `CLI` — абсолютный путь к `scripts/telegram.py`; это обозначения, не команды для буквального копирования. Клиент работает с личным Telegram по MTProto, не с ограниченным Bot API.

## Типовые просьбы владельца

- «Покажи последние сообщения с коллегой» → `me`, `dialogs`, сверка имени/username/ID, `read`.
- «Найди обсуждение договора в нашем чате» → `read --search договор`; результат по одному чату.
- «Собери новости из этих трёх каналов» → проверить список каналов, прочитать каждый, объединить повторы и дать ссылки `https://t.me/<username>/<message_id>` для публичных каналов. Не выдавать недоступные приватные источники за прочитанные.
- «Ответь на это конкретное сообщение» → получить точный контекст и авторизацию; для reply использовать native Telethon `reply_to`, пример ниже.
- «Отправь документ» → проверить файл и адресата, `send-file`; результат подтверждается именем/размером/ID.
- «Подключи мой второй аккаунт и создай отдельный навык» → `--account second login`, подтвердить идентичность, `install-skill`. API-пара общая, auth key и сессия независимы.

## Основной CLI

```text
PY CLI --account main me
PY CLI accounts
PY CLI --account main dialogs --limit 20
PY CLI --account main folders
PY CLI --account main read --target @example --limit 10
PY CLI --account main read --target @example --search договор --limit 20
PY CLI --account main download --target @example --id 123 --output /absolute/private/media
PY CLI --account main send --target me --text-file /absolute/private/test.txt --approved
PY CLI --account main edit --target me --id 123 --text-file /absolute/private/revised.txt --approved
PY CLI --account main send-file --target @example --file /absolute/report.pdf --caption "Отчёт" --approved
PY CLI --account main react --target @example --id 123 --emoji 🤝 --approved
PY CLI --account second login
PY CLI --account second install-skill
```

`@example` — placeholder: обязательно заменить проверенным реальным адресатом. Перед `react` прочитайте точное сообщение и проверьте отсутствие своей прежней реакции. CLI не проверяет полномочия за владельца; агент проверяет согласие до `--approved`. Для `edit` CLI допускает только сообщения подключённого аккаунта. Русскоязычное сообщение клиенту/наставнику не завершайте точкой. Read/search не помечают чат прочитанным автоматически.

Чаты, группы, супергруппы, каналы доступны этому аккаунту в рамках реальных прав Telegram. Чтение канала не даёт права публиковать в нём. Для числового ID сначала прогрейте entity cache через `dialogs`; если аккаунт не имеет доступа, не обходите его и не вступайте в чат без поручения. Функция `folders` перечисляет серверные фильтры и включённые peers; правила динамического включения/исключения папки интерпретируйте отдельно, это не полный готовый состав папки.

## Расширение через готовый Telethon

Весь MTProto не дублируется в CLI. Для конкретной разрешённой задачи агент может создать небольшой локальный сценарий через этот же клиент/конфигурацию, с тем же lock и проверкой идентичности. Пример ответа на сообщение (только после согласования текста и адресата):

```python
import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path('/ABSOLUTE/telegram-agent-kit/scripts')))
import telegram as kit
from telethon import TelegramClient

async def reply():
    config = kit.credentials()
    base = kit.HOME / 'accounts/main'
    client = TelegramClient(str(base), config['api_id'], config['api_hash'],
                            flood_sleep_threshold=0, request_retries=0)
    try:
        await client.connect()
        me = await client.get_me()
        import json
        assert me.id == json.loads(base.with_suffix('.json').read_text())['id']
        peer = await client.get_entity('@VERIFIED_RECIPIENT')
        original = await client.get_messages(peer, ids=123)
        assert original is not None
        text = Path('/ABSOLUTE/private/approved-reply.txt').read_text()
        sent = await client.send_message(peer, text, reply_to=original.id, parse_mode=None)
        checked = await client.get_messages(peer, ids=sent.id)
        assert checked.sender_id == me.id and checked.raw_text == text
        kit.emit({'message_id': sent.id, 'verified': True})
    finally:
        await client.disconnect()

with kit.account_lock('main'):
    asyncio.run(reply())
```

Замените абсолютные пути, адресата и ID; пример не исполняйте буквально. Не храните ключи внутри сценария. Для другого alias измените и session path, и lock вместе.

Другие доступные функции готовой библиотеки, включайте только по поручению:

| Задача | Telethon | Условие |
|---|---|---|
| Контакты | `functions.contacts.GetContactsRequest(hash=0)` | Содержимое приватно, не публиковать |
| Ответ / пересылка | `send_message(reply_to=...)`, `forward_messages` | Проверенные источник, адресат и разрешение |
| Альбом, фото, видео | `send_file` | Согласованный файл, проверка вида медиа после отправки |
| Пост в канале | `send_message` | Нужны фактические права публикации |
| Участники группы | `iter_participants` | Только доступная информация и разрешённая задача; не массовая рассылка |
| Закрепление | `pin_message` | Права админа, явное поручение |
| Отметить прочитанным | `send_read_acknowledge` | Это внешнее изменение, требуется поручение |
| Создать канал / вступить | `functions.channels.CreateChannelRequest`, `JoinChannelRequest` | Отдельное поручение; никакого авто-вступления |
| События / наблюдение | `events.NewMessage` | Согласованные чаты, время работы, владелец процесса, порядок остановки |
| Удалить сообщения | `delete_messages` | Точный объём и явное разрешение; проверить свои/чужие права |

Подробности и ограничения: https://docs.telethon.dev/en/stable/quick-references/client-reference.html и https://core.telegram.org/api. Библиотека не даёт обхода приватности, прав админа, FloodWait или блокировки аккаунта. Предоставлены примеры основных сценариев и маршрут к остальному API; поддержка каждой операции Telegram отдельной командой не заявляется.
