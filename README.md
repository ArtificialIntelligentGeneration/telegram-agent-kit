# Telegram Agent Kit — SI Gen

[English quickstart](README.en.md)

Один раз подключите свои Telegram-аккаунты к локальному агенту ChatGPT Work / Codex. Одна пара API ID / API hash, отдельные сессии аккаунтов, вход по QR, постоянные навыки. Репозиторий обезличен: здесь нет чужих ключей, сессий, телефонов и переписок.

**Агенту: сначала прочитайте [полную инструкцию настройки](docs/ONBOARDING.md).** Выполняйте её на постоянном компьютере владельца, где доступны локальные файлы, терминал и управление браузером. Обычный веб-чат ChatGPT и временная облачная песочница не обеспечивают сохранение сессии на компьютере пользователя.

Готовый клиент использует Telethon, без собственного переписывания MTProto. Вход вызывает `qr_login()` → PNG из `qr.url` → `wait()`; Telethon обрабатывает перенос дата-центра. Срок QR задаёт Telegram, истёкший код обновляется. Пароль 2FA вводится локально, не сохраняется. Повторный запуск использует SQLite-сессию.

- [Установка, браузер, ключи, QR, навыки и приёмка](docs/ONBOARDING.md)
- [Чаты, каналы, группы, поиск, файлы, реакции и расширенные возможности](docs/EXAMPLES.md)
- [Ошибки и восстановление](docs/TROUBLESHOOTING.md)
- [Проверки и границы доказательств](docs/VALIDATION.md)
- [Постоянный навык](skills/telegram-account/SKILL.md)

```sh
python3 scripts/bootstrap.py
.venv/bin/python scripts/telegram.py configure
.venv/bin/python scripts/telegram.py --account main login
.venv/bin/python scripts/telegram.py --account main me
.venv/bin/python scripts/telegram.py --account main install-skill
```

На Windows используйте `py scripts/bootstrap.py` и `.venv\Scripts\python.exe` вместо `.venv/bin/python`. Настройку ведёт агент; владелец только подтверждает доступы, вводит код сайта/2FA и сканирует QR.

Локальные приватные данные: `~/.telegram-agent/`; ключи — `credentials.json`, сессии — `accounts/<alias>.session`, проверенная идентичность — `accounts/<alias>.json`. Установленные навыки Codex по умолчанию — `~/.codex/skills/telegram-<alias>/SKILL.md`. Переменная `TELEGRAM_AGENT_HOME` позволяет агенту указать согласованное постоянное хранилище вне репозитория; это значение нужно записать в навыке и применять в каждом новом процессе.

Не публикуйте локальную конфигурацию. `.gitignore` — дополнительная защита, основная защита — хранение секретов вне Git. Удаление рабочего репозитория не должно удалять приватную сессию, но путь к клиенту в навыке тогда потребуется восстановить. Сессия работает до её отзыва Telegram/владельцем; бессрочную авторизацию обещать нельзя.
