from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from urllib.parse import quote
import functools
import time
import sqlite3
import os


app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'ISI_SECRET_KEY_ANDA_DISINI')
app.config['DATABASE'] = os.path.join(app.instance_path, 'booking_app.db')

ADMIN_WHATSAPP_NUMBER = os.environ.get('ADMIN_WHATSAPP_NUMBER', 'ISI_NOMOR_WHATSAPP_ANDA_DISINI')

def admin_required(f):
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Anda harus login untuk mengakses halaman ini.', 'warning')
            return redirect(url_for('login'))
        
        # Hanya user dengan ID 1 atau 2 sebagai admin yang boleh lewat
        if session['user_id'] not in [1, 2]:
            flash('Akses ditolak. Halaman ini hanya untuk admin.', 'danger')
            return redirect(url_for('index'))
            
        return f(*args, **kwargs)
    return decorated_function

# --- koneksi ke database ---
def get_db():
    conn = sqlite3.connect(app.config['DATABASE'])
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    db = get_db()
    with app.open_resource('schema.sql', mode='r') as f:
        db.cursor().executescript(f.read())
    db.commit()
    db.close()
    flash('Database berhasil diinisialisasi.')

@app.cli.command('init-db')
def init_db_command():
    init_db()
    print('Database telah diinisialisasi.')

# --- Inisialisasi Database Saat Pertama Kali Jalan ---
@app.before_request
def ensure_db_exists():
    """Memastikan direktori instance dan file database ada sebelum setiap request."""
    if not os.path.exists(app.instance_path):
        os.makedirs(app.instance_path)
    if 'db_initialized' not in app.config:
        if not os.path.exists(app.config['DATABASE']):
            init_db()
        app.config['db_initialized'] = True

# --- Routes Utama ---

@app.route('/')
def index():
    db = get_db()
    venues_query = """
        SELECT v.id, v.name, v.address, v.image_file, MIN(f.hourly_rate) as starting_price
        FROM venues v
        JOIN fields f ON v.id = f.venue_id
        GROUP BY v.id, v.name, v.address, v.image_file
        ORDER BY v.name;
    """
    venues = db.execute(venues_query).fetchall()
    db.close()
    return render_template('index.html', venues=venues)

@app.route('/booking')
def booking_form():
    if 'user_id' not in session:
        flash('Anda harus login terlebih dahulu untuk melakukan booking.', 'warning')
        return redirect(url_for('login'))
    
    db = get_db()
    fields_query = """
        SELECT f.id, f.name, f.sport_type, v.name as venue_name
        FROM fields f
        JOIN venues v ON f.venue_id = v.id
        ORDER BY v.name, f.name;
    """
    fields = db.execute(fields_query).fetchall()
    db.close()

    return render_template('booking.html', fields=fields)

@app.route('/schedule')
def schedule():
    db = get_db()

    query = """
        SELECT
            v.name as venue_name,
            f.name as field_name, f.sport_type,
            b.booking_date, b.start_time,
            u.name as user_name
        FROM venues v
        JOIN fields f ON v.id = f.venue_id
        LEFT JOIN bookings b ON f.id = b.field_id
        LEFT JOIN users u ON b.user_id = u.id
        ORDER BY v.name, f.name, b.booking_date, b.start_time;
    """
    rows = db.execute(query).fetchall()
    db.close()

    schedule_data = {}
    for row in rows:
        # Buat entri untuk venue jika belum ada
        venue = schedule_data.setdefault(row['venue_name'], {})

        # Buat entri list 'fields' untuk venue jika belum ada
        fields = venue.setdefault('fields', {})

        # Buat entri untuk lapangan spesifik jika belum ada
        field = fields.setdefault(row['field_name'], {
            'sport_type': row['sport_type'],
            'bookings': []
        })

        # Jika ada data booking (bukan NULL), tambahkan ke list booking lapangan
        if row['booking_date']:
            field['bookings'].append({
                'date': row['booking_date'],
                'time': row['start_time'],
                'user': row['user_name'] if row['user_name'] else 'Data Pengguna Dihapus'
            })

    return render_template('schedule.html', schedule_data=schedule_data)

@app.route('/book', methods=['POST'])
def book():
    """Membuat booking PENDING dan mengarahkan ke halaman konfirmasi WhatsApp."""
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']
    field_id = request.form['field_id']
    booking_date = request.form['date']
    start_time = request.form['time']

    db = get_db()
    cursor = db.cursor()

    try:
        field_info = cursor.execute(
            "SELECT f.hourly_rate, f.name as field_name, v.name as venue_name FROM fields f JOIN venues v ON f.venue_id = v.id WHERE f.id = ?", 
            (field_id,)
        ).fetchone()

        if not field_info:
            flash('Lapangan tidak ditemukan.', 'error')
            return redirect(url_for('booking_form'))
        
        gross_amount = field_info['hourly_rate']
        
        order_id = f"PRIMEBOOK-{int(time.time())}"

        cursor.execute(
            'INSERT INTO bookings (user_id, field_id, order_id, booking_date, start_time, gross_amount, status) VALUES (?, ?, ?, ?, ?, ?, ?)',
            (user_id, field_id, order_id, booking_date, start_time, gross_amount, 'Pending')
        )
        booking_id = cursor.lastrowid
        db.commit()

        # Arahkan ke halaman konfirmasi dengan ID booking
        return redirect(url_for('booking_confirmation', booking_id=booking_id))

    except sqlite3.IntegrityError:
        db.rollback()
        flash('Jadwal yang Anda pilih sudah dibooking.', 'error')
        return redirect(url_for('booking_form'))
    finally:
        db.close()

# Tambahkan fungsi baru ini di app.py

@app.route('/booking/confirm/<int:booking_id>')
def booking_confirmation(booking_id):
    """Menampilkan halaman detail booking dan link konfirmasi WhatsApp."""
    if 'user_id' not in session:
        return redirect(url_for('login'))

    db = get_db()
    booking = db.execute(
        """
        SELECT b.id, b.booking_date, b.start_time, b.gross_amount, b.order_id,
               f.name as field_name, v.name as venue_name
        FROM bookings b
        JOIN fields f ON b.field_id = f.id
        JOIN venues v ON f.venue_id = v.id
        WHERE b.id = ? AND b.user_id = ?
        """, (booking_id, session['user_id'])
    ).fetchone()
    db.close()

    if not booking:
        flash('Booking tidak ditemukan.', 'error')
        return redirect(url_for('index'))

    # Siapkan pesan untuk WhatsApp
    message = (
        f"Halo, saya ingin konfirmasi pembayaran untuk booking:\n\n"
        f"ID Pesanan: *{booking['order_id']}*\n"
        f"Venue: *{booking['venue_name']}*\n"
        f"Lapangan: *{booking['field_name']}*\n"
        f"Tanggal: *{booking['booking_date']}*\n"
        f"Jam: *{booking['start_time']}*\n\n"
        f"Total Transfer: *Rp {booking['gross_amount']:,.0f}*\n\n"
        f"Saya akan segera mengirimkan bukti transfer. Terima kasih."
    )
    # URL-encode pesan untuk link WhatsApp
    encoded_message = quote(message)
    # Ganti baris tersebut menjadi seperti ini
    whatsapp_url = f"https://wa.me/{ADMIN_WHATSAPP_NUMBER}?text={encoded_message}"

    return render_template('booking_confirmation.html', booking=booking, whatsapp_url=whatsapp_url)

@app.route('/admin/dashboard')
@admin_required # <-- Gunakan decorator yang baru kita buat
def admin_dashboard():
    """Menampilkan halaman utama dashboard admin dengan statistik."""
    db = get_db()
    
    total_users = db.execute('SELECT COUNT(id) FROM users').fetchone()[0]
    total_bookings = db.execute('SELECT COUNT(id) FROM bookings').fetchone()[0]
    confirmed_bookings = db.execute("SELECT COUNT(id) FROM bookings WHERE status = 'Confirmed'").fetchone()[0]
    
    # Ambil total pendapatan dari booking yang sudah dikonfirmasi
    total_revenue = db.execute("SELECT SUM(gross_amount) FROM bookings WHERE status = 'Confirmed'").fetchone()[0]
    
    # Pastikan total_revenue bukan None jika tidak ada booking
    total_revenue = total_revenue or 0

    db.close()
    
    stats = {
        'total_users': total_users,
        'total_bookings': total_bookings,
        'confirmed_bookings': confirmed_bookings,
        'total_revenue': total_revenue
    }
    
    return render_template('admin_dashboard.html', stats=stats)

@app.route('/admin/confirmations')
@admin_required
def admin_confirmations():
    # Catatan: Untuk aplikasi nyata, halaman ini harus diproteksi dengan login admin.
    db = get_db()
    pending_bookings = db.execute(
        """
        SELECT b.id, b.order_id, b.booking_date, b.start_time, u.name as user_name, f.name as field_name, v.name as venue_name
        FROM bookings b
        JOIN users u ON b.user_id = u.id
        JOIN fields f ON b.field_id = f.id
        JOIN venues v ON f.venue_id = v.id
        WHERE b.status = 'Pending'
        ORDER BY b.created_at
        """
    ).fetchall()
    db.close()
    return render_template('admin_confirm.html', bookings=pending_bookings)

@app.route('/admin/confirm/<int:booking_id>', methods=['POST'])
@admin_required
def confirm_payment(booking_id):
    # Catatan: Halaman ini juga harus diproteksi
    db = get_db()
    db.execute("UPDATE bookings SET status = 'Confirmed' WHERE id = ?", (booking_id,))
    db.commit()
    db.close()
    flash(f"Booking ID {booking_id} telah dikonfirmasi.", "success")
    return redirect(url_for('admin_confirmations'))

# Rute untuk menampilkan SEMUA booking dengan opsi manajemen
@app.route('/admin/bookings')
@admin_required
def admin_manage_bookings():
    db = get_db()
    all_bookings = db.execute(
        """
        SELECT b.id, b.order_id, b.booking_date, b.start_time, b.status,
               u.name as user_name, f.name as field_name, v.name as venue_name
        FROM bookings b
        JOIN users u ON b.user_id = u.id
        JOIN fields f ON b.field_id = f.id
        JOIN venues v ON f.venue_id = v.id
        ORDER BY b.created_at DESC
        """
    ).fetchall()
    db.close()
    return render_template('admin_manage_bookings.html', bookings=all_bookings)

# Rute untuk membatalkan booking (mengubah status)
@app.route('/admin/booking/cancel/<int:booking_id>', methods=['POST'])
@admin_required
def cancel_booking(booking_id):
    db = get_db()
    db.execute("UPDATE bookings SET status = 'Cancelled' WHERE id = ?", (booking_id,))
    db.commit()
    db.close()
    flash(f"Booking ID {booking_id} telah dibatalkan.", "warning")
    return redirect(url_for('admin_manage_bookings'))

# Rute untuk menghapus booking secara permanen
@app.route('/admin/booking/delete/<int:booking_id>', methods=['POST'])
@admin_required
def delete_booking(booking_id):
    db = get_db()
    db.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
    db.commit()
    db.close()
    flash(f"Booking ID {booking_id} telah dihapus permanen.", "danger")
    return redirect(url_for('admin_manage_bookings'))

# Rute untuk menampilkan & menambah lapangan
@app.route('/admin/fields', methods=['GET', 'POST'])
@admin_required
def admin_manage_fields():
    db = get_db()
    
    if request.method == 'POST':
        # Logika untuk menambah lapangan baru
        venue_id = request.form['venue_id']
        name = request.form['name']
        sport_type = request.form['sport_type']
        hourly_rate = request.form['hourly_rate']
        
        db.execute(
            'INSERT INTO fields (venue_id, name, sport_type, hourly_rate) VALUES (?, ?, ?, ?)',
            (venue_id, name, sport_type, hourly_rate)
        )
        db.commit()
        flash(f"Lapangan '{name}' berhasil ditambahkan.", "success")
        return redirect(url_for('admin_manage_fields'))

    # Logika untuk menampilkan semua lapangan (method GET)
    fields = db.execute(
        """
        SELECT f.id, f.name, f.sport_type, f.hourly_rate, v.name as venue_name
        FROM fields f JOIN venues v ON f.venue_id = v.id
        ORDER BY v.name, f.name
        """
    ).fetchall()
    
    # Ambil juga daftar venue untuk dropdown di form
    venues = db.execute('SELECT id, name FROM venues ORDER BY name').fetchall()
    
    db.close()
    return render_template('admin_manage_fields.html', fields=fields, venues=venues)

# Rute untuk menghapus lapangan
@app.route('/admin/field/delete/<int:field_id>', methods=['POST'])
@admin_required
def delete_field(field_id):
    # Peringatan: Menghapus lapangan bisa menyebabkan error jika sudah ada booking terkait.
    # Untuk aplikasi nyata, sebaiknya lapangan di-nonaktifkan, bukan dihapus.
    # Namun, untuk saat ini kita akan menghapusnya.
    db = get_db()
    # Pertama, hapus semua booking yang terkait dengan lapangan ini untuk menghindari error foreign key
    db.execute("DELETE FROM bookings WHERE field_id = ?", (field_id,))
    db.execute("DELETE FROM fields WHERE id = ?", (field_id,))
    db.commit()
    db.close()
    flash(f"Lapangan ID {field_id} dan semua booking terkait telah dihapus.", "danger")
    return redirect(url_for('admin_manage_fields'))

@app.route('/bookings')
def booking_list():
    """Menampilkan daftar booking yang dimiliki oleh pengguna yang sedang login."""
    if 'user_id' not in session:
        flash('Anda harus login untuk melihat daftar booking.', 'warning')
        return redirect(url_for('login'))

    user_id = session['user_id']
    db = get_db()
    
    # Query kompleks untuk menggabungkan data dari 4 tabel
    bookings_query = """
        SELECT
            b.booking_date, b.start_time, b.status, -- <<< TAMBAHKAN INI
            f.name as field_name, f.sport_type,
            v.name as venue_name
        FROM bookings b
        JOIN users u ON b.user_id = u.id
        JOIN fields f ON b.field_id = f.id
        JOIN venues v ON f.venue_id = v.id
        WHERE b.user_id = ?
        ORDER BY b.booking_date, b.start_time;
    """
    bookings = db.execute(bookings_query, (user_id,)).fetchall()
    db.close()

    return render_template('bookings.html', bookings=bookings)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])
        db = get_db()
        try:
            db.execute('INSERT INTO users (name, email, password) VALUES (?, ?, ?)', (name, email, password))
            db.commit()
            flash('Pendaftaran berhasil. Silakan login.', 'success')
        except sqlite3.IntegrityError:
            flash('Email sudah terdaftar. Silakan gunakan email lain.', 'error')
            return render_template('register.html')
        finally:
            db.close()
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        db.close()
        
        if user and check_password_hash(user['password'], password):
            session.clear()
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            flash(f"Selamat datang kembali, {user['name']}!", 'info')
            return redirect(url_for('index'))
        else:
            flash('Login gagal. Periksa kembali email dan password Anda.', 'error')
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Anda berhasil logout.', 'info')
    return redirect(url_for('index'))

# --- Routes Statis ---

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

if __name__ == '__main__':
    app.run(debug=True, port=5001)