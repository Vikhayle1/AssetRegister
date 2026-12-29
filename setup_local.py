"""One-time setup for a clean local PostgreSQL installation."""
import getpass
import os
import secrets
import subprocess
import sys
from pathlib import Path

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".env"
ROLE = "asset_register_user"
DATABASES = ("asset_register", "asset_register_test")


def configure(port, admin_password):
    """Create dedicated databases and a non-superuser application role."""
    password = secrets.token_hex(24)
    with psycopg.connect(host="127.0.0.1", port=port, dbname="postgres",
                         user="postgres", password=admin_password,
                         autocommit=True, connect_timeout=5) as connection:
        if connection.info.server_version < 140000:
            raise RuntimeError("PostgreSQL 14 or later is required.")
        if connection.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (ROLE,)).fetchone():
            raise RuntimeError(f"Role {ROLE} already exists. Use your existing .env or contact the database administrator.")
        for name in DATABASES:
            if connection.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,)).fetchone():
                raise RuntimeError(f"Database {name} already exists; setup will not overwrite it.")
        created = []
        connection.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
            sql.Identifier(ROLE), sql.Literal(password)))
        try:
            for name in DATABASES:
                connection.execute(sql.SQL("CREATE DATABASE {} OWNER {}").format(
                    sql.Identifier(name), sql.Identifier(ROLE)))
                created.append(name)
        except Exception:
            for name in reversed(created):
                connection.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
            connection.execute(sql.SQL("DROP ROLE {}").format(sql.Identifier(ROLE)))
            raise

    values = {
        "SECRET_KEY": secrets.token_hex(32),
        "DATABASE_URL": f"postgresql+psycopg://{ROLE}:{password}@127.0.0.1:{port}/{DATABASES[0]}",
        "TEST_DATABASE_URL": f"postgresql+psycopg://{ROLE}:{password}@127.0.0.1:{port}/{DATABASES[1]}",
        "CAPTURER_PASSWORD": secrets.token_urlsafe(12),
        "APPROVER_PASSWORD": secrets.token_urlsafe(12),
    }
    lines = (ROOT / ".env.example").read_text(encoding="utf-8").splitlines()
    with ENV.open("x", encoding="utf-8") as output:
        if os.name == "posix":
            ENV.chmod(0o600)
        for line in lines:
            key = line.partition("=")[0]
            output.write((f"{key}={values[key]}" if key in values else line) + "\n")


def main():
    if not ENV.exists():
        print("Enter the password you chose for the PostgreSQL postgres account.")
        port = int(input("PostgreSQL port [5432]: ").strip() or "5432")
        configure(port, getpass.getpass("PostgreSQL password: "))
        print("Created the application database, test database and .env.")
    else:
        print("Using existing .env; no databases or passwords will be overwritten.")

    for command in (["db", "upgrade"], ["seed"]):
        subprocess.run([sys.executable, "-m", "flask", "--app", "app:create_app", *command],
                       cwd=ROOT, check=True)
    print("Setup complete. Open .env for your capturer and approver passwords.")
    print("Start the app with: python run_local.py")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, psycopg.Error, subprocess.CalledProcessError) as exc:
        print(f"Setup failed: {exc}", file=sys.stderr)
        sys.exit(1)
