"""Memposting draf yang sudah disetujui ke Instagram lewat Graph API resmi."""
import os
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).parent
API = "https://graph.facebook.com/v21.0"
token = os.environ["IG_ACCESS_TOKEN"]
ig_id = os.environ["IG_USER_ID"]
repo = os.environ["GITHUB_REPOSITORY"]
branch = os.environ.get("GITHUB_REF_NAME", "main")

draft_id = os.environ.get("DRAFT_ID", "").strip() or (ROOT / "drafts" / "latest.txt").read_text().strip()
folder = ROOT / "drafts" / draft_id
if not folder.exists():
    sys.exit(f"Draf {draft_id} tidak ditemukan")
if (folder / "published.txt").exists():
    sys.exit(f"Draf {draft_id} sudah pernah diposting. Dibatalkan agar tidak dobel.")

caption = (folder / "caption.txt").read_text(encoding="utf-8")
image_url = f"https://raw.githubusercontent.com/{repo}/{branch}/drafts/{draft_id}/image.jpg"


def check(r):
    if not r.ok:
        sys.exit(f"Gagal: {r.status_code} {r.text}")
    return r.json()


# 1. buat container media
r = requests.post(f"{API}/{ig_id}/media", data={
    "image_url": image_url, "caption": caption, "access_token": token,
})
creation_id = check(r)["id"]

# 2. tunggu sampai siap
for _ in range(20):
    s = check(requests.get(f"{API}/{creation_id}", params={
        "fields": "status_code", "access_token": token}))
    if s.get("status_code") == "FINISHED":
        break
    if s.get("status_code") == "ERROR":
        sys.exit(f"Media error: {s}")
    time.sleep(5)

# 3. publikasikan
r = requests.post(f"{API}/{ig_id}/media_publish", data={
    "creation_id": creation_id, "access_token": token})
post_id = check(r)["id"]
(folder / "published.txt").write_text(post_id)
print("Berhasil diposting. ID:", post_id)
