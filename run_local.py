"""Start the web app, the scheduled reminder worker and local SMTP inbox."""
import os
import subprocess
import sys
from pathlib import Path
from threading import Thread

from dotenv import load_dotenv

from app import create_app
from app.local_mail import create_inbox

ROOT = Path(__file__).resolve().parent


def main():
    if not (ROOT / ".env").exists():
        sys.exit("Run setup_local.py first.")
    load_dotenv(ROOT / ".env")
    app = create_app()
    smtp = mailbox = worker = None
    try:
        if os.getenv("LOCAL_MAIL", "true").lower() == "true":
            smtp, mailbox = create_inbox(app.config["SMTP_PORT"])
            Thread(target=mailbox.serve_forever, daemon=True).start()
            print("Local SMTP inbox: http://127.0.0.1:8025", flush=True)
        worker = subprocess.Popen(
            [sys.executable, "-m", "flask", "--app", "app:create_app", "reminders"],
            cwd=ROOT,
        )
        print("Asset register: http://127.0.0.1:8000", flush=True)
        app.run(host="127.0.0.1", port=8000, debug=False, use_reloader=False)
    finally:
        if worker is not None:
            worker.terminate()
            worker.wait(timeout=10)
        if mailbox is not None:
            mailbox.shutdown()
            mailbox.server_close()
        if smtp is not None:
            smtp.stop()


if __name__ == "__main__":
    main()
