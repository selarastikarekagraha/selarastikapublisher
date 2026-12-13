"""Mengirim draf terbaru ke email untuk disetujui."""
import os
import smtplib
from email.message import EmailMessage
from pathlib import Path

ROOT = Path(__file__).parent
draft_id = (ROOT / "drafts" / "latest.txt").read_text().strip()
folder = ROOT / "drafts" / draft_id
caption = (folder / "caption.txt").read_text(encoding="utf-8")
repo = os.environ.get("GITHUB_REPOSITORY", "USER/REPO")
approve_url = f"https://github.com/{repo}/actions/workflows/publish.yml"

msg = EmailMessage()
msg["Subject"] = f"[Draf Instagram] {draft_id} - menunggu persetujuan"
msg["From"] = os.environ["SMTP_USER"]
msg["To"] = os.environ["EMAIL_TO"]
msg.set_content(
    f"Draf baru siap.\n\nID draf: {draft_id}\n\n"
    f"UNTUK MEMPOSTING:\n1. Buka {approve_url}\n"
    f"2. Tekan 'Run workflow'\n3. Isi draft_id dengan: {draft_id}\n\n"
    f"Kalau tidak ingin diposting, abaikan email ini.\n\n"
    f"----- CAPTION -----\n{caption}\n"
)
msg.add_attachment(
    (folder / "image.jpg").read_bytes(),
    maintype="image", subtype="jpeg", filename="image.jpg",
)

host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
port = int(os.environ.get("SMTP_PORT", "465"))
with smtplib.SMTP_SSL(host, port) as s:
    s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
    s.send_message(msg)
print("Email terkirim ke", msg["To"])
