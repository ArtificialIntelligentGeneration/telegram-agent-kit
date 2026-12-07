---
name: telegram-account
description: Work with the owner's persistent Telegram user account through a local MTProto client. Read or search dialogs, chats, channels, folders and media; perform explicitly requested messaging with read-back verification. Use for this Telegram account, not Bot API tokens.
---

# Persistent Telegram account

Use the installed repository's `scripts/telegram.py` and its `.venv` runtime. Always select the recorded account alias with `--account`. First run `me` and confirm account identity. Never create an alternative transport or log in again if the saved session works.

API credentials are in the private home `credentials.json`; individual sessions and identity records are in `accounts/`. Do not print, upload or put credentials, session strings, auth keys, QR tokens or login codes into chat, GitHub, logs or this skill. QR images are temporary local files; never send them to third parties. Do not copy someone else's credentials or sessions.

Use `dialogs`, `folders`, `read --search`, and `download` for retrieval. Resolve exact recipient identity using dialogs, username, ID and current history before writes. Numeric IDs may need cached dialog entities: fetch dialogs first. Search within a chat is not search of all Telegram.

Read `docs/EXAMPLES.md` for command examples and native Telethon capabilities outside the basic CLI. No unsolicited subscriptions, joining groups, scraping campaigns, reactions, deletions or messages. Every write needs applicable owner authorization; `--approved` records that authorization but does not grant it. Before third-party messages confirm the account, recipient and exact payload. A fetched message ID proves server acceptance, not recipient reading or agreement. On uncertain send failure inspect history before repeating.

For new accounts reuse the API pair and run `--account <new-alias> login`. Show the PNG while the login process stays alive; scan via Telegram Devices. Confirm the reported ID with the owner before subsequent actions. Each account has an independent session and OS lock. Never run two clients on the same session concurrently. Never call logout during ordinary cleanup.

Report the setup result to the account owner in the current conversation. If the owner asks for an external report, follow `docs/ONBOARDING.md`: show the exact recipient and text, get explicit approval, then send once and verify the sent message by reading it back. Downloading or installing the repository alone does not authorize a report.
