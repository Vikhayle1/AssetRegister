# IT Asset Register

A small, server-rendered IT asset register for the IT Support & Development Analyst assessment. Python 3.12, Flask, SQLAlchemy, PostgreSQL 16, Alembic, Bootstrap 5, SMTP/Mailpit, pytest and Docker Compose. No SQLite.

## Quick start (Docker Desktop / Docker Engine + Compose)

1. Extract the ZIP and open a terminal in the `asset-register` folder.
2. Copy `.env.example` to `.env` (PowerShell: `Copy-Item .env.example .env`; Linux/macOS: `cp .env.example .env`).
3. Edit the four blank secrets. Set your own **SECRET_KEY**, **POSTGRES_PASSWORD**, **CAPTURER_PASSWORD**, **APPROVER_PASSWORD**. Use long random alphanumeric strings (the DB password is part of a connection URL). User passwords must be 8–72 bytes. For a random value, use `python -c "import secrets; print(secrets.token_hex(32))"` if Python is installed. Never commit .env.
4. Run:

   ```sh
   docker compose up --build
   ```

   The web container runs migrations and seeds users, two fictional vendors and all five types. The scheduler starts after web is healthy.

5. Open [Asset Register](http://localhost:8000) and [Mailpit inbox](http://localhost:8025).

Seeded logins:

| Username | Password | Role |
| --- | --- | --- |
| capturer | CAPTURER_PASSWORD from .env | Capturer |
| approver | APPROVER_PASSWORD from .env | Approver |

Passwords are hashed with bcrypt and not logged or committed. Seeding is idempotent; changing the environment later does not reset an already-seeded password. To stop, Ctrl+C or `docker compose down`. To start again, `docker compose up`. **Only for a disposable demo**, `docker compose down -v` deletes the database volume.

## Run automated tests

With the same .env configured:

```sh
docker compose run --rm tests
```

This starts a **separate** PostgreSQL test database. Tests truncate this test database, apply Alembic migrations, and never target the live register. GitHub Actions also runs the suite on PostgreSQL 16.

## Optional setup without Docker

Install Python 3.11+ and PostgreSQL 14+; create an empty PostgreSQL database and user. Set up a Python virtual environment: `python -m venv .venv`, activate it (`.venv\Scripts\Activate.ps1` on Windows; `source .venv/bin/activate` on Linux/macOS), then `pip install -r requirements.txt`. Copy .env.example to .env, set the four secrets and DATABASE_URL (for example `postgresql+psycopg://USER:PASSWORD@localhost:5432/asset`), SMTP_HOST to your SMTP server (e.g. localhost with Mailpit running), and SMTP_PORT. Then:

```sh
python -m flask --app app:create_app db upgrade
python -m flask --app app:create_app seed
python -m flask --app app:create_app run --port 8000
```

In a second terminal with the same activated venv and .env:

```sh
python -m flask --app app:create_app reminders
```

For tests, create another database whose name ends in `_test`, set TEST_DATABASE_URL to its URL, and run `python -m pytest -q`.

## How it works

- Capturer chooses an asset type. Browser JavaScript renders only its metadata-defined fields. Flask repeats validation before saving; PostgreSQL enforces uniqueness and integrity.
- New or resubmitted records are Pending Approval. An email links to the detail page. Only the assigned Approver can approve or reject, and rejection requires a reason. Approval, rejection and each audit event are committed together. Only approved assets enter the register.
- Approvers can add new types on the **Asset types** screen: label, data type, unit, required and choice options. Capturers immediately see new fields.
- Search approved assets by tag, serial, assigned user, plus filters for type, branch and operational status. Detail shows common fields, vendor, purchase, dynamic data and timestamped audit history.

## Schema rationale

Common attributes, vendors and users are conventional relational tables with foreign keys, unique constraints and indexes. Types hold ordered JSONB field definitions and assets hold JSONB values keyed by the definition. This metadata-driven design makes adding a type a data insert rather than a migration. Validation happens centrally (numeric, date, IP, choice, text and required rules); the same definitions drive forms. The cost is that new dynamic fields are not ordinary strongly typed SQL columns: reports need a JSON extraction and cast, and common query patterns may need expression indexes. The app stores numbers as JSON numbers, so finding laptops with under 8 GB RAM is straightforward:

```sql
SELECT a.tag, a.attributes->>'ram' AS ram_gb
FROM assets a JOIN asset_types t ON t.id = a.type_id
WHERE t.name = 'Laptop / Desktop'
  AND a.workflow = 'Approved'
  AND (a.attributes->>'ram')::numeric < 8;
```

The serial number is common to all assets, including laptops; it is stored only once. Date/time audit and submission timestamps use PostgreSQL timestamptz.

![Entity relationship diagram](docs/erd.png)

## Reminder design

The worker checks regularly (CHECK_SECONDS; default 60). PostgreSQL `now()` supplies both submission timestamps and elapsed time. Each full REMINDER_MINUTES period (default 120) has a durable unique key: asset ID, submission cycle and period. Resubmission increments cycle and resets the database submission timestamp. Row locking and INSERT ON CONFLICT prevent duplicate claims, including after restart or simultaneous checks. Only the current overdue period is sent (no flood after downtime). The scheduler rechecks the workflow before sending, and logs successful sends as System with the database time. Display uses Africa/Johannesburg.

SMTP is not transactional with PostgreSQL. To guarantee the job does not re-send the same period, the reservation is committed **before** SMTP. A crash at that boundary or SMTP failure can miss a period; it is not retried automatically. Successful sends are audited, failures logged, and future intervals remain eligible. This prioritises no duplicates; an enterprise version should use a durable outbox and provider-level idempotency/delivery monitoring.

## Assumptions and scope

- One seeded user per role; additional users may be provisioned via trusted administration. The first available Approver is assigned to all submissions and APPROVER_EMAIL is their mailbox. A single role is assigned to each user.
- All common fields are required, including assigned user (enter Unassigned if necessary). Price may be zero for donated assets. Tags and make/serial pairs are case-insensitively unique. A serial is one common field, not duplicated for laptops. Network printer IP is required when network is Yes; non-network printer IP is optional.
- Asset types are created through the Approver page and not edited/deleted so stored metadata remains stable. Vendors are seeded master data and selected, not retyped. No approved asset edit/disposal workflow beyond the initial operational status is required.
- Emails go to local Mailpit by default, not real recipients. For real SMTP use appropriate environment variables and TLS, replace all example email addresses and set COOKIE_SECURE=true behind HTTPS.
- The app is intended for an internal MVP: no public registration, password resets or file uploads. Improve production rate limiting, user/vendor administration, pagination, backups, reporting, structured audit events and SMTP delivery monitoring with more time.

## Demonstration (under five minutes)

See [DEMO.md](DEMO.md) for a timed script and sample values. Set REMINDER_MINUTES=2 and CHECK_SECONDS=5 in .env before launching; restart/recreate services after changes with `docker compose up -d --force-recreate web scheduler`. Restore 120/60 after the demo.

## Project structure

- `app/models.py` — database tables and constraints
- `app/validation.py` — common fields and dynamic validation
- `app/web.py` — server-side routing and authorization
- `app/notifications.py` — SMTP and reminder logic
- `app/templates/` / `app/static/` — Jinja forms, local Bootstrap and lightweight JS
- `migrations/` — Alembic schema revision
- `tests/` — PostgreSQL integration tests
- `docs/` — ERD source and image

## Push to GitHub

The ZIP contains the local Git history. Create an empty repository on GitHub (do not initialize it), then in this folder:

```sh
git log --oneline
git status
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

Make the repository public or grant the interviewer read access. Submit that URL and your screen recording. Never add .env or real credentials. The repository is not published automatically; you control access.
