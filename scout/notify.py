"""Delivers the digest: a GitHub issue assigned to the owner (GitHub emails them), plus SMTP email if configured.
Speakers are never contacted; these messages go only to the committee member."""
import os
import smtplib
import ssl
from email.message import EmailMessage

import httpx

ISSUE_LIMIT = 60000  # GitHub's issue body limit is 65,536 characters


def create_issue(title, body, assignee, repo=None, token=None, client=None):
    """Returns the issue URL, or None when not running with a token (e.g. locally)."""
    repo = repo or os.environ.get("GITHUB_REPOSITORY")
    token = token or os.environ.get("GITHUB_TOKEN")
    if not repo or not token:
        return None
    if len(body) > ISSUE_LIMIT:
        body = body[:ISSUE_LIMIT] + "\n\n*(Cut for length; the full digest is in the digests/ folder.)*"
    client = client or httpx.Client(timeout=30)
    url = f"https://api.github.com/repos/{repo}/issues"
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    payload = {"title": title, "body": body, "assignees": [assignee], "labels": ["speaker-digest"]}
    r = client.post(url, headers=headers, json=payload)
    if r.status_code == 422:  # label or assignee not accepted: still post the digest
        payload.pop("labels")
        r = client.post(url, headers=headers, json=payload)
    r.raise_for_status()
    return r.json().get("html_url")


def send_email(subject, body, env=None, smtp_factory=None):
    """Sends only when SMTP_USER, SMTP_PASSWORD and EMAIL_TO exist. Returns True if sent."""
    env = env if env is not None else os.environ
    user, password, to = env.get("SMTP_USER"), env.get("SMTP_PASSWORD"), env.get("EMAIL_TO")
    if not (user and password and to):
        return False
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, user, to
    msg.set_content(body)
    host, port = env.get("SMTP_HOST") or "smtp.gmail.com", int(env.get("SMTP_PORT") or 465)
    factory = smtp_factory or (lambda: smtplib.SMTP_SSL(host, port, context=ssl.create_default_context()))
    with factory() as s:
        s.login(user, password)
        s.send_message(msg)
    return True
