# Contributing

Use Python 3.10+ and Windows for hardware work. The HTTP security tests use only the standard library and fake RGB responses; they must not change physical lights.

~~~powershell
python -m unittest discover -s tests -v
python -m py_compile app/server.py scripts/connect-phone.py scripts/export-source.py
~~~

Keep frontend JavaScript ES5-compatible for Android 4.2: use XHR and existing CSS fallbacks rather than fetch, promises, arrow functions or an untested modern layout. Use textContent for hardware/server strings. Verify portrait/landscape and both themes on real hardware when available.

Never add an API that accepts arbitrary shell commands, file paths, PowerShell fragments or unrestricted vendor operations. Preserve token, Host/Origin/client validation and request limits. Do not claim an RGB delivery response is physical hardware readback.

Keep personal data and runtime state under .local/. Do not commit logs, credentials, device IDs, proprietary DLLs or downloaded executables. Add security regression cases for HTTP changes. Run Export-Source.cmd and inspect the archive before sharing.

UI layout and protocol changes require reloading the phone. Backend changes require restarting the service. Sign-in startup path/privilege changes require rerunning setup with -Autostart. Report what was actually verified and what hardware remains untested.

License: MIT for original contributions; retain third-party notices and do not submit vendor code without redistribution rights.
