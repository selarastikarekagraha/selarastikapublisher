"""Membuat draf konten (gambar + caption) dan menyimpannya di drafts/<id>/.
Pakai:  python generate.py            -> memakai AI sesuai config.json
        python generate.py --sample   -> konten contoh tanpa API (untuk tes tampilan)
"""
import datetime
import json
import os
import re
import sys
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
HISTORY = ROOT / "history.json"
W, H = 1080, 1350  # rasio 4:5, ukuran ideal feed Instagram


def load_history():
    return json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else []


def build_prompt(past):
    return f"""Kamu content strategist Instagram. Buat SATU postingan gambar baru.

Niche: {CFG['niche']}
Target audiens: {CFG['audience']}
Gaya bahasa: {CFG['tone']}
Bahasa: {CFG['language']}
Pilihan pilar konten (pilih satu): {', '.join(CFG['pillars'])}
Hindari topik: {', '.join(CFG['banned_topics'])}
Judul yang sudah pernah dipakai (jangan ulangi tema yang sama): {past[-30:]}

Balas HANYA dengan JSON valid, tanpa teks lain, dengan kunci:
- "pillar": nama pilar yang dipilih
- "headline": judul kuat, maksimal 60 karakter
- "points": array 3 poin singkat, masing-masing maksimal 70 karakter
- "caption": caption lengkap 600-1000 karakter, hook di kalimat pertama, isi bernilai, ajakan interaksi di akhir
- "hashtags": array 8-12 hashtag relevan (dengan tanda #)
Pastikan semua isi akurat dan tidak melebih-lebihkan. Jika menyebut dalil, hanya yang kamu yakin sahih, dan sebutkan sumbernya."""


def parse_json(text):
    match = re.search(r"\{.*\}", text, re.S)
    return json.loads(match.group(0))


def ask_gemini(prompt):
    model = CFG["model"]
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
        json={
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        },
        timeout=120,
    )
    if not r.ok:
        sys.exit(f"Gemini error {r.status_code}: {r.text}")
    return parse_json(r.json()["candidates"][0]["content"]["parts"][0]["text"])


def ask_claude(prompt):
    import anthropic

    client = anthropic.Anthropic()
    msg = client.messages.create(
        model=CFG["model"],
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}],
    )
    return parse_json("".join(b.text for b in msg.content if b.type == "text"))


def ask_ai(past):
    prompt = build_prompt(past)
    if CFG.get("provider", "claude") == "gemini":
        return ask_gemini(prompt)
    return ask_claude(prompt)


SAMPLE = {
    "pillar": "Tips praktis",
    "headline": "3 Kebiasaan Kecil yang Bikin Usaha Lebih Rapi",
    "points": [
        "Catat setiap pemasukan dan pengeluaran hari itu juga",
        "Pisahkan uang pribadi dan uang usaha",
        "Evaluasi angka penjualan tiap akhir minggu",
    ],
    "caption": "Contoh caption untuk tes tampilan.",
    "hashtags": ["#contoh", "#tes"],
}


def font(kind, size):
    for p in CFG[f"font_{kind}"]:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


def wrap(draw, text, fnt, max_w):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def render(content, out_path):
    c = CFG["colors"]
    img = Image.new("RGB", (W, H), c["background"])
    d = ImageDraw.Draw(img)
    pad = 90
    max_w = W - 2 * pad

    d.rectangle([0, 0, W, 16], fill=c["accent"])
    d.text((pad, 90), content["pillar"].upper(), font=font("bold", 34), fill=c["accent"])

    size = 88
    while size > 44:
        f = font("bold", size)
        lines = wrap(d, content["headline"], f, max_w)
        if len(lines) <= 4:
            break
        size -= 4
    y = 170
    for line in lines:
        d.text((pad, y), line, font=f, fill=c["text"])
        y += int(size * 1.25)

    y += 40
    d.rectangle([pad, y, pad + 120, y + 8], fill=c["accent"])
    y += 60

    pf = font("regular", 42)
    for i, pt in enumerate(content["points"], 1):
        d.ellipse([pad, y, pad + 64, y + 64], fill=c["accent"])
        nf = font("bold", 36)
        nw = d.textlength(str(i), font=nf)
        d.text((pad + 32 - nw / 2, y + 10), str(i), font=nf, fill=c["background"])
        ty = y
        for line in wrap(d, pt, pf, max_w - 100):
            d.text((pad + 100, ty), line, font=pf, fill=c["text"])
            ty += 56
        y = max(ty, y + 64) + 36

    d.text((pad, H - 110), CFG["handle"], font=font("bold", 36), fill=c["muted"])
    img.save(out_path, "JPEG", quality=92)


def main():
    sample = "--sample" in sys.argv
    history = load_history()
    content = SAMPLE if sample else ask_ai(history)

    draft_id = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S")
    folder = ROOT / "drafts" / draft_id
    folder.mkdir(parents=True, exist_ok=True)

    render(content, folder / "image.jpg")
    caption = content["caption"].strip() + "\n\n" + " ".join(content["hashtags"])
    (folder / "caption.txt").write_text(caption, encoding="utf-8")
    (folder / "content.json").write_text(
        json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (ROOT / "drafts" / "latest.txt").write_text(draft_id, encoding="utf-8")

    if not sample:
        history.append(content["headline"])
        HISTORY.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Draf dibuat:", draft_id)


if __name__ == "__main__":
    main()
