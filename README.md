# News Pulse

A web-based console for managing **News Tickers** (scrolling crawls) and **Justins**
(lower-third CG graphics) for broadcast. Agents create and route items through an
approval workflow; the CG **DataLink** server pulls approved rows directly from the
database (or via the read-only API) and fires them on air.

Built with **Django 5 + PostgreSQL + Docker**, session auth + RBAC, and a glassmorphism UI.

---

## Architecture

```
Browser ──(HTTPS)──> Nginx ──> Gunicorn (Django) ──> PostgreSQL
                         │              │
                         │              ├── Tickers / Justins / DataLink / Audit / Accounts apps
                         │              └── RBAC (Django Groups): admin, ticker_agent, justin_agent, auditor
                         └── serves /static/
                                    │
                              CG DataLink Server ──(read-only SELECT)──> PostgreSQL
```

- **Write path:** Agents/Admins use the web console. Items persist with UUID PKs,
  audit fields, soft-delete, and a status state machine.
- **Read path (CG):** The CG DataLink server connects with a **least-privilege,
  read-only DB role** (see `scripts/create_readonly_role.sql`) and polls
  `tickers_ticker` / `justins_justin` for `status IN ('approved','on_air')` within
  the schedule window — or consumes `GET /api/v1/tickers/` and `/api/v1/justins/`.

---

## Features

| Module | Description |
|--------|-------------|
| Dashboard | Live KPI cards (live tickers, on-air justins, pending approval, active datalinks) + recent activity |
| Ticker Board | Create/edit/approve/route news crawls through a workflow |
| Justin Board | Lower-third CG graphics (template, style, animation, position, duration) |
| DataLink Manager | Encrypted CG connection profiles, connectivity test, credential export |
| User Management | Admin CRUD users and assign roles |
| Audit Logs | Append-only activity trail + CSV export |

### Workflow (Ticker & Justin)
`draft → pending → approved → on_air → aired` (with `rejected`/`recall` branches).
**Approve/Reject is admin-only** (separation of duties). Agents author and route.

---

## Quick start (Docker)

```bash
cp .env.example .env
# Edit .env: set STRONG SECRET_KEY, POSTGRES_*, and DATALINK_FERNET_KEY
docker compose up --build
```

The entrypoint runs migrations, seeds RBAC groups, creates a superuser
(`DJANGO_SUPERUSER_*`), and starts Gunicorn behind Nginx on `:80`.

Generate the Fernet key for credential encryption:

```bash
python manage.py generate_datalink_key   # add the printed value to DATALINK_FERNET_KEY
```

Open `http://localhost/`, log in, and create a ticker → submit → (as admin) approve → set on air.

### Local (non-Docker) dev

```bash
pip install -r requirements.txt
cp .env.example .env            # set DATABASE_URL to your local Postgres
python manage.py migrate
python manage.py seed_groups
python manage.py createsuperuser
python manage.py runserver
```

---

## Configuration (environment variables)

| Variable | Purpose |
|----------|---------|
| `SECRET_KEY` | Django secret (generate a strong random value) |
| `DEBUG` | `1` dev only; always `0` in prod |
| `ALLOWED_HOSTS` | Comma-separated hosts (e.g. `news.example,127.0.0.1`) |
| `DATABASE_URL` | `postgres://user:pass@host:5432/db` (psycopg) |
| `DATALINK_FERNET_KEY` | Fernet key for encrypting CG DB passwords (`generate_datalink_key`) |
| `POSTGRES_*` | Used by `docker-compose` to provision the DB |
| `CREATE_SUPERUSER` / `DJANGO_SUPERUSER_*` | First-run superuser provisioning |
| `SESSION_COOKIE_SECURE` / `CSRF_COOKIE_SECURE` | Forced off when `DEBUG=1` |

---

## API contract (CG integration)

Read-only endpoints (Token auth via DRF). Create a token for the CG in Django admin
(**Auth Token**):

```
GET /api/v1/tickers/?format=json   # only live (approved/on_air) tickers
GET /api/v1/justins/?format=json   # only live justins
```

Suggested CG poll (equivalent to direct DB read):

```sql
SELECT id, text, priority, style, loop_count, status, scheduled_start, scheduled_end
FROM tickers_ticker
WHERE is_deleted = false AND status IN ('approved','on_air')
  AND (scheduled_start IS NULL OR scheduled_start <= now())
  AND (scheduled_end   IS NULL OR scheduled_end   >= now())
ORDER BY priority DESC, created_at DESC;
```

Apply the same pattern to `justins_justin`.

---

## Security

- **RBAC** via Django Groups; approve/reject restricted to admins.
- **Credential encryption:** CG DB passwords encrypted at rest with Fernet
  (`DATALINK_FERNET_KEY`), never stored or logged in plaintext.
- **Least privilege:** the CG connects with a read-only PG role — a leaked
  credential cannot write/delete. Run `scripts/create_readonly_role.sql` as DBA.
- CSRF protection, hardened session cookies (`Secure`/`HttpOnly`/`SameSite`),
  parameterized ORM (no raw SQL), autoescaped templates (XSS-safe).
- All mutating actions and credential accesses are written to the immutable `AuditLog`.
- Login throttling ready via `LOGIN_RATE_LIMIT`.

---

## Testing

```bash
pip install -r requirements.txt -r requirements-dev.txt
python manage.py test          # 15 tests: workflow, RBAC, crypto, audit export, dashboard
```

Covers: Ticker/Justin state machines, invalid-transition guards, audit logging,
DataLink encryption at rest + blank-password preservation, RBAC (agent vs admin),
and dashboard KPI wiring.

---

## Deployment notes

- `docker-compose.yml` includes `db` (Postgres 16), `web` (Gunicorn), and `nginx`
  (reverse proxy + static serving). Enable the TLS server block in
  `nginx/default.conf` with real certs for production.
- Set `SECURE_SSL_REDIRECT`, `SECURE_HSTS_*` in `news_pulse/settings/prod.py`.
- Back up PostgreSQL regularly; the read-only role script is idempotent.
- For high scale, add Redis caching + Django Channels (WebSocket live board updates)
  — see roadmap.

## Roadmap
- WebSocket live board updates (Django Channels)
- Scheduled/recurring tickers, bulk approve
- CI (GitHub Actions) running migrations + tests in Docker
- Per-organization multi-tenancy (currently single newsroom)
- MFA / SSO (OAuth2/OIDC)
