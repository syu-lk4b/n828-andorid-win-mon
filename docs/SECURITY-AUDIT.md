# Source security review / 源码安全检查

Review date: 2026-10-26. Scope: this project's HTTP handler, Python subprocess calls, RGB request validation, PowerShell launch/setup/task scripts, local secrets, source packaging and documentation. Vendor DLL internals, drivers, Android firmware and network infrastructure were not audited.

## Findings and changes

| Finding | Impact | Treatment |
| --- | --- | --- |
| Tokens, local paths, IPs and diagnostics mixed with source/backups | Accidental disclosure when publishing the whole folder | Private .local/ storage, ignored runtime/binary paths, curated screenshots and allowlist exporter |
| Token accepted in request URL | Appears in server/proxy paths and may leak via URL handling | Fragment-based phone URL; API accepts only X-Panel-Token header; no request-path logging; Referrer-Policy: no-referrer |
| JSON arrays/null, malformed lengths and non-ASCII credentials not handled consistently | Exceptions / request handling failures | Explicit schema/type/length/range checks, ASCII credential gate and regression tests |
| No explicit Host/Origin check | Unnecessary cross-origin/DNS-rebinding exposure | Exact Host and same-origin checks, no permissive CORS, no form-encoded POST support |
| Unbounded writes/connections and idle sockets | Local denial-of-service amplification | 8 concurrent handlers, socket timeout, 2 KiB body limit, 6 RGB changes/second |
| All use tied to one computer and elevated startup | More permissions than monitoring needs; difficult safe reuse | Auto-detected local config, monitor-only default, Limited monitor task, RGB opt-in |
| Hard-coded hardware descriptions | Other users see incorrect metrics labels | Detect CPU/GPU names and logical thread count; do not invent CPU temperature or unsupported GPU metrics |
| Proprietary/vendor binaries and history mixed into a potential source release | Redistribution and privacy confusion | MIT for original code only; separate dependency notices; no vendor/ADB/Python binaries in exported source |

## Remaining risks (not fixed by a token)

1. **Plaintext HTTP and old Android.** Intended for a trusted LAN. There is no TLS, network attacker resistance, or modern phone-hardening guarantee.
2. **Administrator RGB service.** The current vendor adapter runs in the elevated service context; it is not separated by a hardened broker. Disable RGB when not needed.
3. **Elevated writable startup code.** Highest-privilege autostart reads scripts/config from the project directory. Another process/user or cloud sync able to modify them can affect what runs with elevation. A protected installation and broker architecture would be needed to eliminate this class of risk.
4. **Vendor driver/library trust.** Proprietary hardware code is outside this review. Compatibility is only verified on the documented test machine, not arbitrary boards/cards.
5. **Availability.** Bounds reduce resource abuse but are not comprehensive denial-of-service protection. Python http.server is not a production-facing server.
6. **Local secrets.** .local/ is not encrypted. Administrators and programs running as the same user can read it. Ignore rules and export selection do not clean old public Git history.

## Validation

The standard-library integration suite exercises real local HTTP requests with a fake RGB backend: missing/incorrect/query/non-ASCII credentials, valid metrics, foreign/null Origin, wrong Host, disallowed clients, invalid JSON types, bounds/boolean values, missing fields, oversized/malformed JSON, form/chunked bodies, invalid length, traversal, field allowlisting and write rate limits. It does not send test RGB commands to physical hardware.

PowerShell sources are parsed for syntax. Setup discovery is exercised against installed dependencies. The source ZIP is checked for excluded paths/binaries and validated with its file hash manifest. Hardware/UI smoke checks are recorded separately after activation; changing the source does not by itself update an already running service.

## 中文摘要

已修复的重点是：发布时混入隐私数据、URL 请求中的令牌、异常 JSON/参数、跨域及 Host 校验、连接和写入资源限制，以及配置绑定个人电脑的问题。已增加回归测试和白名单源码打包。

仍需明确接受的限制包括：HTTP 明文、Android 4.2 老旧系统、灯光管理员服务、可写项目目录中的管理员启动任务，以及厂商闭源驱动/库。请勿将它部署为公网服务；需要严格隔离时，应使用纯监控模式，并进一步设计受保护安装和独立权限代理。
