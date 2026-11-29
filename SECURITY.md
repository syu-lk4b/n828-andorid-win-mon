# Security policy / 安全策略

This is a local-network hardware utility, not a public web service. Python's http.server is not recommended for production Internet services: https://docs.python.org/3/library/http.server.html. The project adds local access restrictions but does not turn it into a hardened public server.

## Trust boundary

- Use only a trusted private LAN and an authorized phone. Do not expose or port-forward the port.
- HTTP is plaintext. A network attacker or compromised Android device may obtain the session token. Legacy Android 4.2 is outside modern security support expectations.
- The allowed phone and local PC can access the listener. APIs additionally require a random per-run header credential. The HTML shell is readable to allowed clients and contains no credential or live data.
- RGB mode elevates the network service and vendor worker. It is optional; fresh configuration is monitor-only. Vendor code and local dependencies are trusted components, not sandboxed.
- An elevated scheduled task running scripts from a user/cloud-writable directory is a local persistence/elevation risk if those files are modified. Use a private local directory, restrict other users' write access, avoid untrusted sync/sharing, or disable RGB autostart. This release does not install immutable code into Program Files or separate RGB into a sandboxed privileged broker.
- IP filtering is an extra restriction, not authentication or encryption. A stolen valid credential still matters; restarting rotates it.

## Sharing safely

Do not upload .local/, tools/platform-tools/, historical copies, raw logs, configuration, device serials or connection.json. Git ignore rules are only preventative: they do not remove already committed files. If an earlier copy was published with a token, remove it from the published history and restart the service. Use Export-Source.cmd for an allowlisted source package and inspect it before uploading.

Source export contains no proprietary DLLs or third-party executables. It is not proof of license compliance for any extra files you add yourself. See THIRD_PARTY_NOTICES.md.

## Reporting

Use the hosting repository's private security reporting channel when available. If it has not been configured, ask the maintainer for a private channel without posting exploit details or credentials in a public issue. Include a minimal reproduction using fake data, affected version/commit, and sanitized environment information. No security contact address or response SLA has been configured yet.

中文：仅限可信局域网，禁止公网转发。HTTP 和旧安卓风险仍然存在；灯光管理员模式及可写目录中的管理员启动任务需要额外信任。请勿公开 .local/、令牌、日志或设备标识。报告漏洞使用私密渠道，不要把真实凭据放入 issue。

See docs/SECURITY-AUDIT.md for the scoped source review, fixes, tests and residual risks. This is not a third-party penetration-test certification.
