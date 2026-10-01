import asyncio
import datetime
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from telethon import errors, types, functions
from telethon.tl.custom.qrlogin import QRLogin

spec = importlib.util.spec_from_file_location('kit', Path(__file__).resolve().parents[1] / 'scripts/telegram.py')
kit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kit)


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = patch.object(kit, 'HOME', Path(self.tmp.name) / 'private')
        self.home.start()

    def tearDown(self):
        self.home.stop()
        self.tmp.cleanup()

    def test_private_credentials_and_alias_isolation(self):
        kit.save_json(kit.HOME / 'credentials.json', {'api_id': 1, 'api_hash': 'a' * 32})
        self.assertEqual(kit.credentials()['api_id'], 1)
        if os.name != 'nt':
            self.assertEqual((kit.HOME / 'credentials.json').stat().st_mode & 0o777, 0o600)
            self.assertEqual(kit.HOME.stat().st_mode & 0o777, 0o700)
        for bad in ('../main', 'Main', '', 'a/b'):
            with self.assertRaises(Exception):
                kit.alias(bad)
        with kit.account_lock('main'):
            with self.assertRaises(OSError):
                with kit.account_lock('main'):
                    pass
            with kit.account_lock('second'):
                pass
        with kit.account_lock('main'):
            pass

    def test_qr_expiry_refresh_wait_registered_before_show_and_cleanup(self):
        async def check():
            events = []
            async def expired():
                events.append('wait1'); raise asyncio.TimeoutError
            async def success():
                events.append('wait2')
            qr1 = SimpleNamespace(url='tg://login?token=Zmlyc3Q', expires=datetime.datetime.now(datetime.timezone.utc), wait=expired)
            qr2 = SimpleNamespace(url='tg://login?token=c2Vjb25k', expires=qr1.expires, wait=success)
            client = SimpleNamespace(qr_login=AsyncMock(side_effect=[qr1, qr2]))
            def show(url):
                self.assertTrue(events)
                self.assertEqual(url, [qr1.url, qr2.url][len(events)-1])
                return SimpleNamespace(save=lambda path: path.write_bytes(b'png'))
            with patch.object(kit.qrcode, 'make', side_effect=show), patch.object(kit, 'emit'):
                await kit.qr_authorize(client, 'main')
            self.assertEqual(client.qr_login.await_count, 2)
            self.assertFalse((kit.HOME / 'login-main.png').exists())
        kit.private_dir(kit.HOME)
        asyncio.run(check())

    def test_2fa_password_not_persisted(self):
        async def check():
            qr = SimpleNamespace(url='tg://login?token=YWJj', expires=datetime.datetime.now(datetime.timezone.utc), wait=AsyncMock(side_effect=errors.SessionPasswordNeededError(request=None)))
            client = SimpleNamespace(qr_login=AsyncMock(return_value=qr), sign_in=AsyncMock())
            with patch.object(kit.getpass, 'getpass', return_value='local-test-password'), patch.object(kit, 'emit'):
                await kit.qr_authorize(client, 'main')
            client.sign_in.assert_awaited_once_with(password='local-test-password')
            self.assertFalse((kit.HOME / 'login-main.png').exists())
        kit.private_dir(kit.HOME)
        asyncio.run(check())

    def test_real_telethon_qr_encoding_and_dc_migration(self):
        async def check():
            user = SimpleNamespace(id=123)
            token = b'\xff\xee\xfa\x00'
            class Fake:
                api_id = 1
                api_hash = 'a' * 32
                def __init__(self):
                    self.calls = []
                    self._switch_dc = AsyncMock()
                    self._on_login = AsyncMock()
                async def __call__(self, request):
                    self.calls.append(request)
                    if isinstance(request, functions.auth.ImportLoginTokenRequest):
                        return types.auth.LoginTokenSuccess(authorization=SimpleNamespace(user=user))
                    if len(self.calls) == 1:
                        return types.auth.LoginToken(expires=datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(seconds=10), token=token)
                    return types.auth.LoginTokenMigrateTo(dc_id=4, token=token)
                def add_event_handler(self, handler, event):
                    asyncio.create_task(handler(None))
                def remove_event_handler(self, handler):
                    pass
            client = Fake()
            qr = QRLogin(client, [])
            await qr.recreate()
            self.assertEqual(qr.url, 'tg://login?token=_-76AA')
            self.assertEqual(await qr.wait(timeout=1), user)
            client._switch_dc.assert_awaited_once_with(4)
            client._on_login.assert_awaited_once_with(user)
            self.assertEqual(client.calls[-1].token, token)
        asyncio.run(check())

    def test_wrong_identity_and_missing_consent_cannot_send(self):
        async def check(wrong, approved):
            kit.save_json(kit.HOME / 'credentials.json', {'api_id': 1, 'api_hash': 'a' * 32})
            kit.save_json(kit.HOME / 'accounts/main.json', {'id': 99 if wrong else 1})
            client = SimpleNamespace(connect=AsyncMock(), disconnect=AsyncMock(), is_user_authorized=AsyncMock(return_value=True), get_me=AsyncMock(return_value=SimpleNamespace(id=1)), get_entity=AsyncMock(), send_message=AsyncMock())
            args = SimpleNamespace(account='main', command='send', target='me', approved=approved)
            with patch.object(kit, 'TelegramClient', return_value=client):
                with self.assertRaises(RuntimeError):
                    await kit.run(args)
            client.send_message.assert_not_awaited()
            client.disconnect.assert_awaited_once()
        asyncio.run(check(True, True))
        asyncio.run(check(False, False))

    def test_install_separate_skills_keeps_paths_and_alias(self):
        destination = Path(self.tmp.name) / 'skills'
        for name in ('main', 'second'):
            with patch.object(kit, 'emit'):
                kit.install_skill(SimpleNamespace(account=name, destination=str(destination)))
            body = (destination / ('telegram-' + name) / 'SKILL.md').read_text()
            self.assertIn('name: telegram-' + name, body)
            self.assertIn('Account alias: `' + name + '`', body)
            self.assertIn(str(kit.HOME), body)
            self.assertIn(str(kit.ROOT), body)

    def test_folders_include_default_filter_without_id(self):
        async def check():
            kit.save_json(kit.HOME / 'credentials.json', {'api_id': 1, 'api_hash': 'a' * 32})
            kit.save_json(kit.HOME / 'accounts/main.json', {'id': 1})
            class Client:
                connect = AsyncMock()
                disconnect = AsyncMock()
                is_user_authorized = AsyncMock(return_value=True)
                get_me = AsyncMock(return_value=SimpleNamespace(id=1))
                async def __call__(self, request):
                    return SimpleNamespace(filters=[types.DialogFilterDefault()])
            with patch.object(kit, 'TelegramClient', return_value=Client()), patch.object(kit, 'emit') as out:
                await kit.run(SimpleNamespace(command='folders', account='main'))
            self.assertEqual(out.call_args[0][0]['id'], 0)
        asyncio.run(check())
