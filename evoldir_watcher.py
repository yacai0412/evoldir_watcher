#!/usr/bin/env python3
"""
Daily evoldir.net postdoc watcher.
Detects new postings since last run and sends email notification via Gmail SMTP.

Usage:
  python3 evoldir_watcher.py [--test]

Config via environment variables:
  EVOLDIR_TO_EMAIL       recipient email address (required)
  EVOLDIR_FROM_EMAIL     sender Gmail address (required)
  EVOLDIR_GMAIL_APP_PW   Gmail app password (required)

State file: ~/.cache/evoldir_watcher/seen_links.txt
"""

import os
import re
import sys
import json
import hashlib
import smtplib
import urllib.request
import urllib.error
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone
from pathlib import Path

BASE_URL = "https://evoldir.net"
INDEX_URL = f"{BASE_URL}/brian/Postdocs.html"
STATE_DIR = Path.home() / ".cache" / "evoldir_watcher"
STATE_FILE = STATE_DIR / "seen_links.json"

MONTH_MAP = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
             "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}

# ── helpers ──────────────────────────────────────────────────────────

def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")

def parse_index(html):
    """Return list of {link, title, date_str, datetime_obj} sorted by date desc."""
    entries = []
    for m in re.finditer(
        r'<a href="(/brian/evoldir/PostDocs//[^"]*)">([^<]*)</a>\s*'
        r'(\d+)\s+KB\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d+)\s+(\d{2}:\d{2})',
        html
    ):
        link, title, _, month_str, day, time = m.groups()
        month = MONTH_MAP[month_str]
        # Year: assume 2026 for now (this page is 2026)
        year = 2026
        dt = datetime(year, month, int(day))
        entries.append({
            "link": BASE_URL + link,
            "title": title,
            "date_str": dt.strftime("%Y-%m-%d"),
            "dt": dt,
        })
    entries.sort(key=lambda x: x["dt"], reverse=True)
    return entries

def fetch_posting_content(url):
    """Get text summary (first 1500 chars) of a posting."""
    try:
        text = fetch(url, timeout=15)
        # Remove EvolDir footer
        text = re.sub(r'\(to\s+subscribe.*?evoldir\.net\)', '', text, flags=re.DOTALL)
        # Collapse whitespace
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()[:1500]
    except Exception:
        return "(could not fetch content)"

def extract_pi_simple(text):
    """Quick PI name extraction."""
    m = re.search(r'(?:contact|email|PI)[:\s]+(?:Prof\.?\s+|Dr\.?\s+)?'
                  r'([A-Z][a-z]+(?:\s+[A-Z][a-z-]+){1,2})', text, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    m = re.search(r'(?:The\s+)?([A-Z][a-z]+(?:\s+[A-Z][a-z-]+){1,2})\s+Lab\b', text)
    if m:
        return m.group(1).strip()
    return ""

def load_state():
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    if STATE_FILE.exists():
        return set(json.loads(STATE_FILE.read_text()))
    return set()

def save_state(links):
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(list(links)))

# ── email ────────────────────────────────────────────────────────────

def send_email(to_addr, from_addr, app_password, subject, html_body):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = to_addr
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        server.login(from_addr, app_password)
        server.sendmail(from_addr, [to_addr], msg.as_string())

def build_email(new_entries):
    """Build HTML email for new postings."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    rows = ""
    for i, e in enumerate(new_entries, 1):
        content = fetch_posting_content(e["link"])
        pi = extract_pi_simple(content)
        pi_display = f"<b>PI: {pi}</b><br>" if pi else ""
        # Take first ~300 chars of content for preview
        preview = content[:400].replace("\n", "<br>")
        rows += f"""
        <tr>
          <td style="padding:10px;border-bottom:1px solid #ddd;vertical-align:top;text-align:center">{i}</td>
          <td style="padding:10px;border-bottom:1px solid #ddd;vertical-align:top">
            <b>{e['date_str']}</b> — {e['title']}<br>
            {pi_display}
            <span style="color:#555;font-size:13px">{preview}...</span><br>
            <a href="{e['link']}" style="font-size:12px">{e['link']}</a>
          </td>
        </tr>"""

    html = f"""<html><body style="font-family:Arial,sans-serif;max-width:800px">
    <h2 style="color:#42426f">🔬 EvolDir New Postdoc Postings — {now}</h2>
    <p>{len(new_entries)} new posting(s) detected since last check.</p>
    <table style="width:100%;border-collapse:collapse">
    {rows}
    </table>
    <hr>
    <p style="color:#999;font-size:11px">Auto-generated by evoldir_watcher.py |
      <a href="https://evoldir.net/brian/Postdocs.html">EvolDir Postdocs</a></p>
    </body></html>"""
    return html

# ── main ─────────────────────────────────────────────────────────────

def main():
    is_test = "--test" in sys.argv

    # Load config
    to_email = os.environ.get("EVOLDIR_TO_EMAIL")
    from_email = os.environ.get("EVOLDIR_FROM_EMAIL")
    app_pw = os.environ.get("EVOLDIR_GMAIL_APP_PW")

    if not all([to_email, from_email, app_pw]):
        print("ERROR: Set EVOLDIR_TO_EMAIL, EVOLDIR_FROM_EMAIL, EVOLDIR_GMAIL_APP_PW")
        sys.exit(1)

    print(f"[{datetime.now()}] Fetching EvolDir index...")
    html = fetch(INDEX_URL)
    entries = parse_index(html)
    print(f"  Found {len(entries)} total postings on the page.")

    seen = load_state()
    all_links = {e["link"] for e in entries}

    if is_test:
        new_entries = entries[:3]  # Show 3 most recent as test
        print("  TEST MODE: showing 3 most recent postings.")
    else:
        new_entries = [e for e in entries if e["link"] not in seen]
        if not new_entries:
            print("  No new postings. Done.")
            return

    print(f"  {len(new_entries)} new postings detected.")

    # Send email
    subject = f"EvolDir New Postdocs: {len(new_entries)} new — {datetime.now().strftime('%Y-%m-%d')}"
    html_body = build_email(new_entries)

    print(f"  Sending email to {to_email}...")
    try:
        send_email(to_email, from_email, app_pw, subject, html_body)
        print("  Email sent!")
    except Exception as e:
        print(f"  Email FAILED: {e}")
        # Don't save state if email failed — will retry tomorrow
        sys.exit(1)

    # Update state only after successful email
    if not is_test:
        save_state(all_links)
        print(f"  State saved ({len(all_links)} links).")

if __name__ == "__main__":
    main()
