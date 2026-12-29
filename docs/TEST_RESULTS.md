# Verification

- Python 3.12, PostgreSQL 16.2 (real database), pinned application dependencies.
- Alembic initial migration generated against PostgreSQL, then successfully upgraded both application and separate test databases.
- `python -m pytest -q`: **7 passed**. Covered approval and register visibility, denial of Capturer approval, rejection with reason, editing and resubmission, title/type metadata, validation/uniqueness, two reminder intervals and no duplicates after session restart, reset on resubmission, anonymous access and CSRF.
- SMTP calls were mocked in the integration tests to verify notification behaviour without contacting external recipients.
- Docker Engine was unavailable in the development environment; the Compose configuration is included but was not run here.
- A local headless browser executable could not start because its underlying Chromium binary was missing. The screen-recording step must be completed on a machine with a working browser. See DEMO.md.
