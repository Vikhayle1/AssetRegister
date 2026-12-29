# IT Asset Register

A small, server-rendered IT asset register for the IT Support & Development Analyst assessment. Python 3.12, Flask, SQLAlchemy, PostgreSQL 16, Alembic, Bootstrap 5, SMTP, pytest and a local Python launcher. No Docker or SQLite required.

## Setup on a clean Windows 10/11 machine (no Docker)

### 1. Install the two prerequisites

- **Python 3.12** from https://www.python.org/downloads/ (3.11+ is supported). In the installer select **Add Python to PATH**.
- **PostgreSQL 16** from https://www.postgresql.org/download/windows/ (14+ supported). Install PostgreSQL Server and optionally pgAdmin. Remember the password you choose for the default database administrator `postgres`; leave port at 5432. Stack Builder is not needed. PostgreSQL should start as a Windows service.

Verify Python with `py -3.12 --version` in a new terminal. If using another supported Python version, adjust the launcher command accordingly.

### 2. Open the project

Extract the entire ZIP, then open the inner `asset-register` folder in VS Code or File Explorer. Open a PowerShell terminal in that folder, where `requirements.txt` and `setup_local.py` are located.

### 3. Create an isolated Python environment and install packages

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

There is no need to activate the virtual environment or change PowerShell execution policy.

### 4. Set up PostgreSQL and initial data

```powershell
.\.venv\Scripts\python.exe setup_local.py
```

Press Enter for the standard port (5432). Enter the PostgreSQL administrator password from the installer (input is hidden). The setup script creates:

- A dedicated non-superuser database role with a generated password.
- Two PostgreSQL databases: `asset_register` and a separate `asset_register_test`.
- A private `.env` containing the connection strings, a random Flask secret and demo account passwords.
- Tables via Alembic migrations and initial users, vendors and asset types via the seed command.

The administrator password is not stored. If `.env` already exists, the script uses that configuration and does not overwrite credentials or recreate the databases.

### 5. Start the application (one command)

```powershell
.\.venv\Scripts\python.exe run_local.py
```

The launcher starts the Flask web app, reminder worker and local test SMTP inbox. No Docker, Mailpit installation or separate terminal for the scheduler is necessary. Keep the terminal open.

- Asset register: http://127.0.0.1:8000
- Local SMTP inbox: http://127.0.0.1:8025

Open `.env` (never share it) for your generated passwords:

| Username | Password | Role |
| --- | --- | --- |
| capturer | CAPTURER_PASSWORD | Capturer |
| approver | APPROVER_PASSWORD | Approver |

Passwords are hashed with bcrypt. The local inbox accepts actual SMTP messages and displays them in a browser, but does not deliver them externally. Messages are retained in memory (up to 200) until the launcher stops. All listeners are bound to the loopback interface; this is for local demonstration only.

Press Ctrl+C to stop the app, reminder worker and inbox. The PostgreSQL Windows service and saved records remain. On subsequent runs, use only step 5.

### Run automated tests (one command)

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The tests load the dedicated TEST_DATABASE_URL from .env, apply Alembic migrations and truncate **only** the test database. GitHub Actions also runs tests on PostgreSQL 16. The test database name must end in `_test`.

### Linux or macOS

Install Python 3.11+ and PostgreSQL 14+, start the PostgreSQL service, and ensure that the `postgres` administrator can connect over TCP with a password. From the project folder:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python setup_local.py
.venv/bin/python run_local.py
```

For tests, use `.venv/bin/python -m pytest -q`.

### Troubleshooting

- **Connection refused:** verify PostgreSQL is running, e.g. open Windows Services and start the PostgreSQL service. Check the port.
- **Password authentication failed:** use the postgres database-password chosen during installation, not the Windows account password.
- **Port already in use:** stop other programs using ports 8000, 8025 or 1025; PostgreSQL uses 5432.
- **Existing role/database but no .env:** do not delete a database containing data. Ask your administrator to supply connection strings, or restore your original .env. For a manual setup, create a dedicated PostgreSQL role with two databases (one ending in _test), copy .env.example, fill the secret and passwords and URLs, and run setup_local.py.
- **Manual or external SMTP:** set LOCAL_MAIL=false and SMTP_HOST, SMTP_PORT and authentication/TLS fields in .env. The launcher will skip the local inbox.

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
- Emails go to the bundled local SMTP inbox by default, not real recipients. For real SMTP use appropriate environment variables and TLS, replace all example email addresses and set COOKIE_SECURE=true behind HTTPS.
- The app is intended for an internal MVP: no public registration, password resets or file uploads. Improve production rate limiting, user/vendor administration, pagination, backups, reporting, structured audit events and SMTP delivery monitoring with more time.

## Demonstration (under five minutes)

See [DEMO.md](DEMO.md) for a timed script and sample values. Set REMINDER_MINUTES=2 and CHECK_SECONDS=5 in .env before launching; stop the launcher with Ctrl+C and run `run_local.py` again. Restore 120/60 after the demo.

## Project structure

- `setup_local.py` — creates local PostgreSQL databases, configuration and initial data
- `run_local.py` — starts the web app, scheduler and SMTP test inbox
- `app/local_mail.py` — loopback-only SMTP inbox for the demo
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
