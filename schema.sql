-- schema.sql (Versi Revisi untuk SQLite)

-- Menghapus tabel lama jika ada, untuk memastikan kebersihan skema saat inisialisasi
DROP TABLE IF EXISTS bookings;
DROP TABLE IF EXISTS fields;
DROP TABLE IF EXISTS venues;
DROP TABLE IF EXISTS users;

-- Tabel Pengguna
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT, -- Perbaikan: Sintaks SQLite untuk auto-increment
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL
);

-- Tabel Venue (Lokasi utama tempat olahraga)
CREATE TABLE venues (
    id INTEGER PRIMARY KEY AUTOINCREMENT, -- Perbaikan: Sintaks SQLite
    name TEXT NOT NULL,
    address TEXT,
    description TEXT,
    image_file TEXT -- Menambahkan kolom gambar langsung di venue untuk kemudahan
);

-- Tabel Lapangan (Unit spesifik di dalam Venue)
CREATE TABLE fields (
    id INTEGER PRIMARY KEY AUTOINCREMENT, -- Perbaikan: Sintaks SQLite
    venue_id INTEGER NOT NULL,
    name TEXT,
    sport_type TEXT NOT NULL, -- 'Futsal' atau 'Badminton'
    hourly_rate DECIMAL(10, 2) NOT NULL,
    FOREIGN KEY (venue_id) REFERENCES venues(id)
);

-- Tabel Booking yang terstruktur
CREATE TABLE bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT, -- Perbaikan: Sintaks SQLite
    user_id INTEGER NOT NULL,
    field_id INTEGER NOT NULL,
    booking_date TEXT NOT NULL, -- Format: YYYY-MM-DD
    start_time TEXT NOT NULL, -- Format: HH:MM
    status TEXT NOT NULL DEFAULT 'Confirmed', -- Status booking, misal: Confirmed, Cancelled
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id),
    FOREIGN KEY (field_id) REFERENCES fields(id),
    UNIQUE(field_id, booking_date, start_time) -- Mencegah booking ganda di waktu yang sama
);

-- Data awal untuk pengembangan
INSERT INTO venues (id, name, address, description, image_file) VALUES
    (1, 'Garuda Futsal', 'Jl. Cakranegara No. 123, Mataram', 'Venue futsal modern dengan 3 lapangan indoor.', 'lapangan 1.jpeg'),
    (2, 'Rajawali Badminton Hall', 'Jl. Malimbo No. 45, Mataram', 'Hall badminton dengan standar internasional.', 'lapangan 2.jpeg'),
    (3, 'King Hell Sport', 'Jl. Kisinan No. 55, Mataram', 'Lapangan basket dengan fasilitas lengkap.', 'lapangan.png');

INSERT INTO fields (venue_id, name, sport_type, hourly_rate) VALUES
    (1, 'Lapangan Futsal A (Sintetis)', 'Futsal', 150000),
    (1, 'Lapangan Futsal B (Sintetis)', 'Futsal', 155000),
    (2, 'Lapangan Badminton 1 (Vinyl)', 'Badminton', 75000),
    (2, 'Lapangan Badminton 2 (Vinyl)', 'Badminton', 80000),
    (3, 'Lapangan Basket 1 (Hell)', 'Basket', 10000),
    (3, 'Lapangan Basket 2 (Hell)', 'Basket', 130000),
    (3, 'Lapangan Basket 3 (Hell)', 'Basket', 150000);