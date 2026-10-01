#!/usr/bin/env python3
"""Persistent multi-account Telegram client; private data stays outside the repo."""
import argparse
import asyncio
from contextlib import contextmanager
import getpass
import json
import os
from pathlib import Path
import re
import sys

from telethon import TelegramClient, errors, functions, types
import qrcode

os.umask(0o077)
ROOT = Path(__file__).resolve().parents[1]
HOME = Path(os.environ.get('TELEGRAM_AGENT_HOME', str(Path.home() / '.telegram-agent')))


def private_dir(path):
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    if os.name != 'nt':
        path.chmod(0o700)


def save_json(path, data):
    private_dir(path.parent)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    if os.name != 'nt':
        temporary.chmod(0o600)
    temporary.replace(path)


def alias(value):
    if not re.fullmatch(r'[a-z][a-z0-9_-]{0,31}', value):
        raise argparse.ArgumentTypeError('Account: lowercase a-z, digits, _ or -, starts with a letter')
    return value


def credentials():
    data = json.loads((HOME / 'credentials.json').read_text(encoding='utf-8'))
    if not isinstance(data.get('api_id'), int) or data['api_id'] <= 0 or not re.fullmatch(r'[0-9a-fA-F]{32}', data.get('api_hash', '')):
        raise ValueError('Invalid local API credentials')
    return data


@contextmanager
def account_lock(name):
    private_dir(HOME / 'accounts')
    path = HOME / 'accounts' / (name + '.lock')
    # OS releases the lock after crashes; the empty file can remain.
    with path.open('a+b') as stream:
        if os.name == 'nt':
            import msvcrt
            stream.seek(0)
            stream.write(b'0')
            stream.flush()
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            if os.name == 'nt':
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream, fcntl.LOCK_UN)


def identity(me):
    return {'id': me.id, 'username': me.username, 'name': me.first_name}


def emit(data):
    print(json.dumps(data, ensure_ascii=False), flush=True)


async def qr_authorize(client, name, attempts=10):
    path = HOME / ('login-' + name + '.png')
    try:
        for _ in range(attempts):
            qr = await client.qr_login()
            # Register wait before displaying QR: early scans must not be missed.
            waiting = asyncio.create_task(qr.wait())
            await asyncio.sleep(0)
            try:
                qrcode.make(qr.url).save(path)
                if os.name != 'nt':
                    path.chmod(0o600)
                emit({'qr_file': str(path), 'expires': qr.expires.isoformat(), 'action': 'Show this PNG locally; scan Telegram Settings > Devices > Link Desktop Device'})
                await waiting
                return
            except asyncio.TimeoutError:
                emit({'status': 'qr_expired_refreshing'})
            except errors.SessionPasswordNeededError:
                password = getpass.getpass('Telegram 2FA password (local, hidden): ')
                try:
                    await client.sign_in(password=password)
                finally:
                    del password
                return
            finally:
                if not waiting.done():
                    waiting.cancel()
                    try:
                        await waiting
                    except asyncio.CancelledError:
                        pass
        raise RuntimeError('QR attempts exhausted; run login again when ready')
    finally:
        path.unlink(missing_ok=True)


async def run(args):
    config = credentials()
    base = HOME / 'accounts' / args.account
    client = TelegramClient(str(base), config['api_id'], config['api_hash'],
                            device_model='Telegram Agent Kit', flood_sleep_threshold=0,
                            request_retries=0)
    record = base.with_suffix('.json')
    try:
        await client.connect()
        if args.command == 'login':
            if not await client.is_user_authorized():
                await qr_authorize(client, args.account)
            me = await client.get_me()
            if record.exists() and json.loads(record.read_text())['id'] != me.id:
                raise RuntimeError('Account identity mismatch; no actions performed')
            save_json(record, identity(me))
            emit({'authorized': identity(me), 'session_saved': True})
            return
        if not await client.is_user_authorized():
            raise RuntimeError('Session is not authorized; run login')
        me = await client.get_me()
        if not record.exists() or json.loads(record.read_text())['id'] != me.id:
            raise RuntimeError('Missing or mismatched account identity; run login and confirm it')
        if args.command == 'me':
            emit(identity(me))
        elif args.command == 'dialogs':
            async for dialog in client.iter_dialogs(limit=args.limit):
                emit({'id': dialog.id, 'name': dialog.name, 'username': getattr(dialog.entity, 'username', None)})
        elif args.command == 'folders':
            result = await client(functions.messages.GetDialogFiltersRequest())
            for folder in result.filters:
                emit({'id': getattr(folder, 'id', 0), 'title': str(getattr(folder, 'title', 'All')), 'peers': [p.to_dict() for p in getattr(folder, 'include_peers', [])]})
        else:
            target = int(args.target) if re.fullmatch(r'-?\d+', args.target) else args.target
            peer = await client.get_entity(target)
            if args.command == 'read':
                async for message in client.iter_messages(peer, limit=args.limit, search=args.search):
                    emit({'id': message.id, 'sender_id': message.sender_id, 'text': message.raw_text, 'media': bool(message.media)})
            elif args.command == 'download':
                message = await client.get_messages(peer, ids=args.id)
                if not message or not message.media:
                    raise RuntimeError('No media in that message')
                destination = Path(args.output).expanduser().resolve()
                private_dir(destination)
                emit({'file': await client.download_media(message, file=str(destination) + os.sep)})
            else:
                if not args.approved:
                    raise RuntimeError('Explicit owner approval required for writes')
                if args.command in ('send', 'edit'):
                    text = Path(args.text_file).read_text(encoding='utf-8')
                    if args.command == 'send':
                        message = await client.send_message(peer, text, parse_mode=None)
                    else:
                        old = await client.get_messages(peer, ids=args.id)
                        if not old or old.sender_id != me.id:
                            raise RuntimeError('Can only edit messages from this account')
                        message = await client.edit_message(peer, args.id, text, parse_mode=None)
                    check = await client.get_messages(peer, ids=message.id)
                    if check.raw_text != text or check.sender_id != me.id:
                        raise RuntimeError('Write sent but read-back mismatch; inspect history, do not retry blindly')
                elif args.command == 'send-file':
                    file = Path(args.file).expanduser().resolve()
                    message = await client.send_file(peer, str(file), caption=args.caption, force_document=True, parse_mode=None)
                    check = await client.get_messages(peer, ids=message.id)
                    if check.sender_id != me.id or not check.file or check.file.name != file.name or check.file.size != file.stat().st_size:
                        raise RuntimeError('File sent but read-back mismatch; inspect history')
                elif args.command == 'react':
                    await client(functions.messages.SendReactionRequest(peer=peer, msg_id=args.id, reaction=[types.ReactionEmoji(emoticon=args.emoji)]))
                    check = await client.get_messages(peer, ids=args.id)
                    if not check.reactions or not any(r.chosen_order is not None and getattr(r.reaction, 'emoticon', None) == args.emoji for r in check.reactions.results):
                        raise RuntimeError('Reaction not confirmed')
                    emit({'chat_id': peer.id, 'message_id': args.id, 'reaction_verified': args.emoji})
                    return
                emit({'chat_id': peer.id, 'message_id': message.id, 'sender_id': me.id, 'verified': True})
    finally:
        await client.disconnect()
        for path in (HOME / 'accounts').glob(args.account + '.session*'):
            if os.name != 'nt':
                path.chmod(0o600)


def install_skill(args):
    destination = Path(args.destination).expanduser().resolve() / ('telegram-' + args.account)
    if destination.exists():
        raise RuntimeError('Skill already exists; inspect before replacing')
    private_dir(destination)
    body = (ROOT / 'skills/telegram-account/SKILL.md').read_text(encoding='utf-8')
    body = body.replace('name: telegram-account', 'name: telegram-' + args.account)
    body += '\n## Local installation\n\nAccount alias: `' + args.account + '`\n\n'
    body += 'Repository: `' + str(ROOT) + '`\nPrivate home: `' + str(HOME) + '`\n'
    python = ROOT / '.venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    body += 'Runtime: `' + str(python) + '`\n\nUse this account explicitly in every command. Read `' + str(ROOT / 'docs/EXAMPLES.md') + '` when needed.\n'
    (destination / 'SKILL.md').write_text(body, encoding='utf-8')
    emit({'skill': str(destination)})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--account', type=alias, default='main')
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('configure')
    sub.add_parser('login')
    sub.add_parser('me')
    sub.add_parser('accounts')
    sub.add_parser('folders')
    p = sub.add_parser('install-skill')
    p.add_argument('--destination', default=str(Path.home() / '.codex/skills'))
    p = sub.add_parser('dialogs'); p.add_argument('--limit', type=int, default=20)
    for name in ('read', 'send', 'edit', 'send-file', 'download', 'react'):
        p = sub.add_parser(name); p.add_argument('--target', required=True)
        if name == 'read':
            p.add_argument('--limit', type=int, default=10); p.add_argument('--search')
        if name in ('edit', 'download', 'react'):
            p.add_argument('--id', required=True, type=int)
        if name in ('send', 'edit'):
            p.add_argument('--text-file', required=True)
        if name == 'send-file':
            p.add_argument('--file', required=True); p.add_argument('--caption', default='')
        if name == 'download':
            p.add_argument('--output', required=True)
        if name == 'react':
            p.add_argument('--emoji', required=True)
        if name in ('send', 'edit', 'send-file', 'react'):
            p.add_argument('--approved', action='store_true')
    args = parser.parse_args()
    if args.command == 'configure':
        if (HOME / 'credentials.json').exists():
            raise RuntimeError('Credentials already saved; do not overwrite silently')
        api_id = int(input('API ID (local): '))
        api_hash = getpass.getpass('API hash (local, hidden): ').strip()
        if api_id <= 0 or not re.fullmatch(r'[0-9a-fA-F]{32}', api_hash):
            raise ValueError('Invalid API ID/hash')
        save_json(HOME / 'credentials.json', {'api_id': api_id, 'api_hash': api_hash})
        emit({'credentials_saved': True, 'path': str(HOME / 'credentials.json')})
    elif args.command == 'accounts':
        for path in sorted((HOME / 'accounts').glob('*.json')):
            emit({'account': path.stem, **json.loads(path.read_text(encoding='utf-8'))})
    elif args.command == 'install-skill':
        install_skill(args)
    else:
        with account_lock(args.account):
            asyncio.run(run(args))


if __name__ == '__main__':
    try:
        main()
    except errors.FloodWaitError as exc:
        print('Telegram rate limit; wait %s seconds. Do not retry now.' % exc.seconds, file=sys.stderr)
        sys.exit(2)
    except (Exception, KeyboardInterrupt) as exc:
        # Exception text may contain secrets or RPC input: only print the class.
        print('Stopped: %s. Consult docs/TROUBLESHOOTING.md; inspect history before repeating writes.' % type(exc).__name__, file=sys.stderr)
        sys.exit(1)
