# URL X-RAY — Security & Privacy Model

## 1. Non-Negotiable Scanner Principles

- Untrusted user-submitted URLs are **never** opened automatically in the user's browser.
- Destination HTML/JS/media payloads are **never** executed and arbitrary files are **never** downloaded.
- All outbound HTTP, TLS, and DNS intelligence operations are enforced server-side.

## 2. SSRF & DNS Rebinding Protection

### DNS Record-Type Separation
- Observational DNS intelligence (`MX`, `NS`, `TXT`, `CNAME`, `A`, `AAAA`) is collected strictly for forensic reporting. Informational records (`MX`, `NS`, `TXT`, `CNAME`) are **not** subjected to indiscriminate public-IP rejection as metadata strings, and are **never** allowed to bypass outbound connection checks.
- Whenever an `A` or `AAAA` address is a candidate for an **outbound TCP/TLS connection**, it must pass `security.ip_guard` before any socket is opened.

### Blocked IP Ranges (Outbound Connections)
- Loopback (`127.0.0.0/8`, `::1`)
- Private networks (RFC 1918 `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`; IPv6 ULA `fc00::/7`)
- Link-local & Cloud Metadata (`169.254.0.0/16`, `fe80::/10`, `169.254.169.254`)
- Carrier-Grade NAT (`100.64.0.0/10`)
- Unspecified (`0.0.0.0/8`, `::`), Multicast, Documentation, Benchmarking, Reserved, and IPv4-mapped IPv6 (`::ffff:0:0/96`)

### Pinned-IP Transport
- To eliminate TOCTOU DNS rebinding between validation and connection, the HTTP transport resolves DNS once per hop via `dnspython`, validates all candidate `A`/`AAAA` addresses, and connects the TCP socket **directly to the validated IP** (`connect_tcp(host=pinned_ip, ...)`), while preserving the original hostname for TLS SNI (`server_hostname`) and the HTTP `Host` header.
- Both IPv4 and IPv6 socket destinations are verified independently in automated tests.

## 3. Comprehensive URL Privacy Lifecycle

Sensitive query parameters (`token`, `auth`, `key`, `api_key`, `apikey`, `secret`, `password`, `passwd`, `pwd`, `session`, `sid`, `sig`, `signature`, `code`, `jwt`, `bearer`, `access_token`, `refresh_token`, `credential`, `private`, `oob`, `state`, `nonce`) and embedded credentials (`user:pass@`) are redacted by `security.url_redactor` across:

- PostgreSQL persistence (`scans`, `redirect_hops`, `threat_findings`, `security_indicators`)
- Application and worker logs
- Error messages and exception handlers
- API JSON responses and PDF report exports
- AI explanation prompts
- Frontend state, displayed URLs, and browser navigation (routes use `/scan/{scan_id}` UUIDs, never raw URL query parameters)
