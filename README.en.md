# Telegram Agent Kit

[Русский README](README.md)

A local Python CLI for an existing Telegram account. Sign in by QR, give the account a local name, and reuse its session on the same machine. The client uses Telethon and Telegram’s MTProto user API.

## Quickstart

Use Python 3.13 on a machine where the checkout can stay. You’ll need an already signed-in Telegram app to scan the QR code. Get your API ID and hash through [Telegram’s API development tools](https://core.telegram.org/api/obtaining_api_id).

```sh
git clone https://github.com/ArtificialIntelligentGeneration/telegram-agent-kit.git
cd telegram-agent-kit
python3.13 scripts/bootstrap.py
.venv/bin/python scripts/telegram.py configure
.venv/bin/python scripts/telegram.py --account main login
.venv/bin/python scripts/telegram.py --account main me
```

On Windows, start with `py -3.13 scripts/bootstrap.py` and use `.venv\Scripts\python.exe` in place of `.venv/bin/python`.

The bootstrap command installs pinned dependencies and runs the local tests. Run `configure` once for a new local installation. During `login`, open the QR image at the path printed by the CLI and scan it from your signed-in Telegram app. If Telegram asks for your two-step verification password, enter it in the hidden terminal prompt.

Check that `me` prints the expected account ID and username. Run it again in a new process to confirm the saved session opens without another QR code. To check read access without posting anything, list up to three dialogs:

```sh
.venv/bin/python scripts/telegram.py --account main dialogs --limit 3
```

## Sessions and permissions

Credentials and account sessions are stored outside the checkout, under `~/.telegram-agent/` by default. Each account alias has its own session and saved identity. Keep those files and login QR images private. The CLI checks account identity before acting and requires explicit owner approval for sending, editing, or reacting.

For a local Codex setup, `--account main install-skill` creates an account-specific skill. Read the [CLI examples](docs/EXAMPLES.md) and [validation notes](docs/VALIDATION.md) for the supported operations and the checks already run on the kit.
