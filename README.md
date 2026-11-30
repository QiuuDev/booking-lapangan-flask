# Booking Lapangan Web App (Flask)

Aplikasi web pemesanan lapangan futsal dan badminton berbasis **Python Flask** dan **SQLite** dengan sistem autentikasi sesi pengguna serta manajemen jadwal booking.

## Fitur Utama

- **Autentikasi Pengguna:** registrasi akun baru, login, dan pengelolaan sesi pengguna.
- **Katalog & Pemesanan Lapangan:** menampilkan pilihan lapangan serta form pemesanan berdasarkan tanggal dan jam.
- **Daftar Booking:** menampilkan riwayat dan daftar jadwal booking yang tersimpan di database SQLite.
- **Antarmuka Web Responsif:** template Jinja2 (`templates/`) dengan styling CSS terpisah (`static/css/style.css`).

## Tech Stack

- **Backend:** Python, Flask
- **Database:** SQLite (`schema.sql`)
- **Frontend:** HTML (Jinja2), CSS
- **WSGI Server:** Gunicorn (siap deploy di Render/VPS)

## Struktur Proyek

```text
booking-lapangan-flask/
├── app.py                  # Aplikasi utama Flask & routing
├── schema.sql              # Skema tabel database SQLite
├── requirements.txt        # Dependensi Python
├── Procfile                # Konfigurasi start command deployment
├── static/css/style.css    # Styling antarmuka
└── templates/              # Template HTML (base, index, booking, bookings, login, register, about, contact)
```

## Cara Menjalankan (Lokal)

1. Clone repositori ini:
   ```bash
   git clone https://github.com/QiuuDev/booking-lapangan-flask.git
   cd booking-lapangan-flask
   ```
2. Buat dan aktifkan virtual environment:
   ```bash
   python -m venv venv
   venv\Scripts\activate      # Windows
   # source venv/bin/activate # Linux/macOS
   ```
3. Install dependensi:
   ```bash
   pip install -r requirements.txt
   ```
4. Jalankan server Flask:
   ```bash
   python app.py
   ```
5. Buka browser di `http://127.0.0.1:5000`.

## Catatan Deployment

- Start command untuk platform seperti Render: `gunicorn app:app`
- Pastikan inisialisasi database menggunakan `schema.sql` telah dijalankan sebelum menerima trafik.

---

Proyek oleh [Muhammad Qodri (@QiuuDev)](https://github.com/QiuuDev)
