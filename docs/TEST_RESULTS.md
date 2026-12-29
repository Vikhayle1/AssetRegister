# Verification

- Python 3.12, PostgreSQL 16.2 (real database).
- On a fresh PostgreSQL cluster, the non-Docker setup script successfully created the dedicated application role, two databases, .env, Alembic tables and seeded data.
- From that new setup, `python -m pytest -q`: **7 passed**. Covered approval and register visibility, denial of Capturer approval, rejection with reason, resubmission, dynamic type metadata, validation/uniqueness, two reminder intervals and duplicate prevention, reset on resubmission, anonymous access and CSRF.
- The local launcher started the app and inbox, both HTTP endpoints returned 200, and a real SMTP test message arrived in the local inbox with its asset-review link displayed. The workflow tests separately mock external notifications.
- The no-Docker setup was verified in the Linux development environment. Windows instructions are included, but the Windows installer and launcher were not executed on a Windows machine here.
- Flask's development server and the in-memory inbox are intended only for a local assessment demo, not a production deployment.
- The screen recording still needs to be captured on a machine with a browser. See DEMO.md.
