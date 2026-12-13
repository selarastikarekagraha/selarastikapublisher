# Instagram Auto-Draft + Approve

Alur: jadwal harian -> Claude membuat konten -> draf dikirim ke email -> Anda setujui
dengan menekan "Run workflow" -> diposting lewat Instagram Graph API.

## Setup
1. Buat repo GitHub **publik** (gambar harus bisa diakses publik oleh Instagram),
   lalu unggah semua isi folder ini.
2. Edit `config.json` (handle, niche, audiens, gaya bahasa, warna).
3. Repo > Settings > Secrets and variables > Actions > New repository secret:
   - ANTHROPIC_API_KEY  : dari console.anthropic.com
   - SMTP_USER          : alamat email pengirim
   - SMTP_PASSWORD      : App Password email
   - EMAIL_TO           : email tujuan draf (boleh sama dengan pengirim)
   - IG_USER_ID         : ID akun Instagram Business/Creator
   - IG_ACCESS_TOKEN    : token dari Meta (perlu diperbarui ~60 hari)
4. Tab Actions > "Buat draf harian" > Run workflow untuk tes pertama.
5. Cek email, lalu setujui lewat tab Actions > "Posting ke Instagram".

## Tes tampilan gambar di komputer sendiri
    pip install Pillow
    python generate.py --sample
