"""A local demonstration-only SMTP inbox. Messages remain in memory."""
from email import policy
from email.parser import BytesParser
from threading import Lock

from aiosmtpd.controller import Controller
from flask import Flask, render_template_string
from werkzeug.serving import make_server

HTML = """
<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Local test inbox</title>
<style>body{font:16px system-ui;max-width:900px;margin:30px auto;padding:0 18px;background:#f5f7fa;color:#182538}
article{background:white;border:1px solid #dce2e9;border-radius:8px;padding:16px;margin:14px 0}
pre{white-space:pre-wrap;overflow-wrap:anywhere}small{color:#58677a}</style></head><body>
<h1>Local test inbox</h1><p>Messages delivered via SMTP for this demonstration. <a href="/">Refresh</a></p>
{% for message in messages %}
<article><h2>{{ message.subject }}</h2>
<small>From: {{ message.sender }} · To: {{ message.recipient }}</small>
<pre>{{ message.body }}</pre>
{% if message.link %}<a href="{{ message.link }}">Review asset</a>{% endif %}
</article>{% else %}<p>No messages yet.</p>{% endfor %}
</body></html>
"""


class Inbox:
    def __init__(self):
        self.messages = []
        self.lock = Lock()

    async def handle_DATA(self, server, session, envelope):
        parsed = BytesParser(policy=policy.default).parsebytes(envelope.content)
        part = parsed.get_body(preferencelist=("plain",))
        body = part.get_content() if part else ""
        # Only link to this local app; all other content is escaped by Jinja.
        link = next((line.removeprefix("Review: ").strip() for line in body.splitlines()
                     if line.startswith(("Review: http://127.0.0.1:8000/assets/",
                                         "Review: http://localhost:8000/assets/"))), "")
        with self.lock:
            self.messages.insert(0, dict(subject=str(parsed.get("Subject", "")),
                                         sender=envelope.mail_from,
                                         recipient=", ".join(envelope.rcpt_tos),
                                         body=body, link=link))
            del self.messages[200:]
        return "250 Message accepted"


def create_inbox(smtp_port=1025, web_port=8025):
    inbox = Inbox()
    mailbox = Flask("local_mail")

    @mailbox.get("/")
    def index():
        with inbox.lock:
            messages = list(inbox.messages)
        return render_template_string(HTML, messages=messages)

    smtp = Controller(inbox, hostname="127.0.0.1", port=smtp_port)
    smtp.start()
    try:
        web = make_server("127.0.0.1", web_port, mailbox, threaded=True)
    except BaseException:
        smtp.stop()
        raise
    return smtp, web
