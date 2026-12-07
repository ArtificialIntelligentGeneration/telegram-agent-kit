# Telegram Agent Kit

Start onboarding with docs/ONBOARDING.md. This is a local persistent user client, not a Bot API bot. Do not invent completion in environments without filesystem/terminal/browser tools.

Keep credentials and sessions outside Git, in the owner's private home. Reuse Telethon QRLogin rather than implementing raw token import manually. Preserve wait-before-display, token expiry refresh, DC migration, hidden 2FA, per-account identity and session lock. Test changes with `python -m unittest discover -s tests`.

Setup does not grant messaging permission to third parties. For any requested external report, confirm the exact recipient and text with the account owner before sending. Never store login secrets or QR tokens in reports. Verify external writes by fetching their exact message IDs; reconcile uncertain outcomes before any retry. Preserve established sessions during ordinary cleanup.
