[Deutsch](ARCHITEKTUR.md) · English

# Architecture

Each installation provides one shared dashboard login for a single Codex account. Each device with local sessions needs its own collector. See [Data sources](DATENQUELLEN.en.md) for details on the counters and the limits of attribution.

## Components

| Path | Responsibility |
| --- | --- |
| `collector/` | Read logs, attribute events, buffer metadata, and send it to the server |
| `server.py`, `schema.py`, `passkeys.py` | FastAPI, input validation, and authentication |
| `analytics.py`, `usage.py`, `limit_history.py`, `api_prices.py`, `agents.py`, `reset_feed.py` | Analytics, reference prices, agent reports, and public information |
| `network_api.py`, `network_policy.py`, `scripts/relay.py` | Network access rules and the optional macOS relay |
| `migrations/` | Versioned PostgreSQL schema |
| `ui/`, `design/` | React interface and Blender script for gauges and icons |
| `scripts/`, `compose.yaml` | Installation, operation, packaging, and backups |

## Data flow

In local mode, the server binds the collector through the `local_monitor` entry in `kv` and blocks further pairing. The collector with `~/.codex-monitor/local.enabled` reports detected sources to `POST /api/agents/local` and receives the enabled sources. The signed-in dashboard saves the selection and Hermes provider filters through `POST /api/integrations`. Sign-in and network access remain independent of the binding. Unbound installations continue to support pairing multiple devices.

    Codex logs → Collector → Local SQLite buffer
                                  ↓ HTTPS + device credential
    Browser → HTTPS → LAN filter → FastAPI ↔ PostgreSQL 18
                                      ↓          ↓
                                 Public news   pg_dump → Local archive

- The macOS relay filters TCP connections before port forwarding. If Docker masks the source address, the container sees the Docker gateway. The host checks the source network before forwarding TLS traffic to a port published only on loopback. The server terminates TLS and allows the configured gateway on this path. On Linux, the application checks the source range directly if the original address is preserved. Retest access after network changes. The deployment mounts neither the Docker socket nor any Codex directories.
- React, TypeScript, Vite, Tailwind, and ECharts produce a locally bundled frontend. LAN clients can download static files, the CA certificate, and the collector package without signing in. The API requires a session cookie or a separate device credential. After signing in, you can access the OpenAPI specification at `/api/openapi.json`. Browser POST requests require the header `X-Monitor: 1`. The server does not allow cross-origin access through CORS. Sign-in and pairing each allow twelve attempts per minute per source address and route. Devices behind the same NAT share this allowance.
- One-time codes expire after ten minutes. The server consumes each code in a database transaction. Sessions last 24 hours. The server stores only SHA-256 digests of the random device and session secrets. The local password is in `.env`. Docker administrators can access deployment secrets. Use disk encryption and protect your backups because the local database and archives are unencrypted.
- PostgreSQL stores devices, sessions, pairing codes, events, and quota readings. The `kv` table holds mappings, costs, read status, news, and backup status. The server runs SQL files in `migrations/` once, in order. A new ID creates a new reading. Existing IDs leave stored records unchanged. The server deduplicates quota readings by window key and second. If two readings for the same second disagree, the first one received wins.
- Sessions without token measurements have unknown values for every token field. The chat list shows their metadata separately until a measurement arrives. Date filters use the session start time. Calculations use measured values only. Hidden paths remain available for corrections and are excluded from token statistics.
- [Live reports](DATENQUELLEN.en.md#live-agents) use a separate path through `/api/activity`. The server instance keeps only the latest snapshot per device in memory. These snapshots bypass the SQLite queue, PostgreSQL and database backups.
- The overview requests the selected and previous periods, the latest quota windows and 15 recent readings via `GET /api/data?compact=true`. `GET /api/data` still includes the full history. On demand the UI loads timestamp and value pairs via `GET /api/limits?key=…`, or up to 50 older readings via `?before=…`. The `before` parameter counts the remaining unread entries.
- The server reuses model statistics and costs across date ranges. New events, project assignments, prices, exchange rates and the start of a new day in Berlin trigger recalculation.
- The server indexes quota readings in memory on startup. It appends new readings and rebuilds the index after out-of-order imports. Restart the web service after a manual database restore. Browsers can reuse versioned JavaScript and CSS assets. API responses and HTML use `no-store`.
- A single application instance runs the news worker and the in-memory sign-in rate limiter. A separate container creates backups daily and on demand. The server components require no AI services.

## Network access rules

Authenticated users can read the current status with `GET /api/network`. The `POST /api/network` endpoint also requires the dashboard password, the current revision, and the usual `X-Monitor` header. The web server passes on only the validated rule, its new revision, the previous revision, and a short expiration deadline. These settings cannot redirect traffic to another server or expand access beyond the configured subnet.

The web container mounts `~/.codex-monitor/network` separately at `/network`. The user agent validates the request in `request.json` again and binds any new port before switching over. It writes the active rule atomically to `active.json` and confirms the change in `status.json` with a timestamp. The interface reports success only after confirmation. The new rule applies immediately to new connections. Devices that lose access have one second to receive the final response before the agent closes their existing connections.

The server retains access to the base port on its configured private IP address. After a port change, the base port rejects every other source address before TLS negotiation. WebAuthn accepts the confirmed active port and the base port. It still requires the configured hostname and an exact HTTPS origin match. The relay does not process passwords or application content.

## Passkey sign-in

The monitor has a single shared account with a randomly generated, stable user ID in `kv`. Passkey registration is independent of the list of data sources. The frontend uses [SimpleWebAuthn Browser](https://simplewebauthn.dev/docs/packages/browser) and the server uses [py_webauthn](https://duo-labs.github.io/py_webauthn/). The server checks the configured host, the HTTPS origin including the port, browser-confirmed user verification, the account ID at sign-in, and the signature counter. Password managers can discover the credentials. The public information endpoint returns only the local destination address and whether a passkey has been registered.

The server binds a random challenge to a short-lived HttpOnly cookie and the operation in progress. For registration, it also binds the challenge to the current session. Each challenge expires after three minutes and can be used once. The challenge cache assumes a single web process. Multiple web processes would need shared storage with atomic operations. The web server never receives biometric data or private passkey material. The database stores public keys, IDs, counters, and timestamps. Sessions expire after 24 hours, as with password sign-in. Removing a passkey deletes its associated sessions from the database.

## Local agent reports

Migration 003 adds the `agent_reports` table. The `POST /api/agents/sync` endpoint validates the device credential and accepts one of the two sources per submission. A newer snapshot replaces the previous snapshot for that device and source. Delayed or repeated imports do not increase the totals. The next successful collection also updates previously missing values. If the source application deletes older readings, the history shown in the monitor may become shorter.

Authenticated `GET /api/data` responses include the reports under `agents`. The server skips revoked sources. After matching Codex calls to visible sessions and projects, it merges them by pseudonymous call ID. Hermes profiles belong to individual devices. The web container has no access to the Codex or Hermes data directories.
