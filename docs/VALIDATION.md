# Проверки и пределы доказательств

Проверено 01.10.2026 по клиентской дате. Python 3.9.6, macOS, Telethon 1.43.2. Версия Telethon закреплена по проверенному runtime; это не утверждение, что она самая новая.

## Автоматические проверки

`python -m unittest discover -s tests` — 7 тестов:

1. Приватный JSON, права 0600/0700 на POSIX, допустимые alias, отдельные locks, блокировка повторного доступа к одному alias.
2. Истечение QR → новый QR; wait зарегистрирован до показа; удаление PNG.
3. Переход к скрытому 2FA и отсутствие сохранённого пароля.
4. Настоящий QRLogin установленного Telethon с моделируемым сервером: base64url без padding, LoginTokenMigrateTo → переключение DC → import token → successful login.
5. Несовпадение account ID и отсутствие согласия блокируют отправку.
6. Отдельные постоянные навыки с точными alias и абсолютными путями.
7. Default Telegram folder без поля ID не ломает перечисление папок.

## Реальный Telegram

На принадлежащем автору авторизованном аккаунте, без публикации ключей:

- повторный запуск клиента в двух новых процессах использует сохранённую сессию;
- `get_me`, чтение диалогов и папок;
- отправка в Избранное, отдельное чтение точного ID/текста, редактирование;
- отправка документа, отдельное скачивание, совпадение байтов;
- создание локального skill-файла;
- выдача нового QR токена реальным Telegram, создание PNG, независимое декодирование PNG и точное совпадение QR URL;
- собственные тестовые сообщения удалены; временная копия сессии и ключи уничтожены вместе с временным каталогом. Основная авторизация сохранена.

Локальные тесты использовали отдельный QR decoder только как инструмент QA; это не обязательная runtime-зависимость.

## Что проверяется у нового владельца

Живое принятие QR его телефоном, реальный ввод его 2FA, получение API credentials на его my.telegram.org, его IP и системные разрешения, Windows/Linux ACL и browser tools, обнаружение установленного навыка в его новом чате. На этом этапе нельзя честно заявить «100% у любого пользователя»: Telegram, доступность агента и личные подтверждения находятся вне комплекта. Для завершения пройти приёмку из ONBOARDING, включая точную идентичность, перезапуск, Избранное и использование навыка.

Расширенные возможности native Telethon перечислены как API-примеры, не как отдельно протестированные CLI-команды. Нет обещания автоматического доступа ко всем приватным чатам или бессрочной сессии.

## Первичные источники

- Telegram, получение API ID/hash: https://core.telegram.org/api/obtaining_api_id
- Telegram, QR expiry, token acceptance и DC migration: https://core.telegram.org/api/qr-login
- Telethon, client/QR login/saved session: https://docs.telethon.dev/en/stable/modules/client.html
- OpenAI, локальное расширение, настройки Computer Use, профиль и website approvals: https://learn.chatgpt.com/docs/chrome-extension
- Официальное расширение ChatGPT от OpenAI: https://chromewebstore.google.com/detail/chatgpt/hehggadaopoacecdllhhajmbjkdcmajg
- GitHub, доступ к private repository через приглашение collaborator: https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/inviting-collaborators-to-a-personal-repository

GitHub private требует авторизации/приглашения; режим публичной ссылки без приглашения обеспечивается публичным обезличенным репозиторием. Секреты нового владельца туда никогда не попадают.
