from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import random

app = Flask(__name__)
app.secret_key = 'dishub_super_secret_key'

def get_db_connection():
    conn = sqlite3.connect('simpeg_dishub.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS pegawai (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nip TEXT UNIQUE NOT NULL,
            nama TEXT NOT NULL,
            jabatan TEXT NOT NULL,
            bidang TEXT NOT NULL,
            golongan TEXT NOT NULL,
            status TEXT NOT NULL
        )
    ''')
    
    # Buat akun admin default
    admin = conn.execute('SELECT * FROM users WHERE username = ?', ('admin',)).fetchone()
    if not admin:
        conn.execute('INSERT INTO users (username, password) VALUES (?, ?)', ('admin', 'dishub123'))
        
    # Isi 50 data pegawai jika tabel masih kosong
    count = conn.execute('SELECT COUNT(*) FROM pegawai').fetchone()[0]
    if count == 0:
        depan = ['Ahmad', 'Budi', 'Citra', 'Dewi', 'Eko', 'Fajar', 'Gita', 'Hendra', 'Indah', 'Joko', 'Kartika', 'Lukman', 'Maya', 'Nugroho', 'Putri', 'Rizky', 'Siti', 'Taufik', 'Wahyu', 'Yuni']
        belakang = ['Santoso, S.T.', 'Pratama, S.Kom.', 'Wijaya, M.T.', 'Kusuma, S.E.', 'Hidayat, A.Md.', 'Saputra, S.H.', 'Lestari, S.Sos.', 'Nugraha, M.M.', 'Ramadhan, S.T.', 'Permata, S.AP.']
        jabatan_list = ['Kepala Seksi', 'Analis Kebijakan', 'Pengawas Lalu Lintas', 'Penguji Kendaraan Bermotor', 'Staf Administrasi', 'Koordinator Lapangan', 'Teknisi Sarana Prasarana']
        bidang_list = ['Lalu Lintas', 'Angkutan Jalan', 'Sarana & Prasarana', 'Pengendalian Operasional', 'Sekretariat']
        golongan_list = ['II/c', 'II/d', 'III/a', 'III/b', 'III/c', 'III/d', 'IV/a', 'IV/b']
        status_list = ['PNS', 'PPPK', 'Honorer']
        
        for i in range(1, 51):
            nip = f"19{random.randint(75, 99)}{random.randint(10, 12):02d}{random.randint(10, 28):02d}20{random.randint(10, 24):02d}{random.randint(1, 2)}0{i:02d}"
            nama = f"{random.choice(depan)} {random.choice(belakang)}"
            jabatan = random.choice(jabatan_list)
            bidang = random.choice(bidang_list)
            golongan = random.choice(golongan_list)
            status = random.choices(status_list, weights=[60, 25, 15])[0]
            conn.execute('INSERT OR IGNORE INTO pegawai (nip, nama, jabatan, bidang, golongan, status) VALUES (?, ?, ?, ?, ?, ?)',
                         (nip, nama, jabatan, bidang, golongan, status))
    conn.commit()
    conn.close()

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password)).fetchone()
        conn.close()
        if user:
            session['user'] = user['username']
            return redirect(url_for('dashboard'))
        else:
            flash('Username atau password salah!', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

@app.route('/')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
        
    q = request.args.get('q', '')
    filter_bidang = request.args.get('bidang', '')
    
    conn = get_db_connection()
    query = 'SELECT * FROM pegawai WHERE 1=1'
    params = []
    
    if q:
        query += ' AND (nama LIKE ? OR nip LIKE ? OR jabatan LIKE ?)'
        params.extend([f'%{q}%', f'%{q}%', f'%{q}%'])
    if filter_bidang:
        query += ' AND bidang = ?'
        params.append(filter_bidang)
        
    query += ' ORDER BY id DESC'
    pegawai = conn.execute(query, params).fetchall()
    
    # Statistik Kartu
    total = conn.execute('SELECT COUNT(*) FROM pegawai').fetchone()[0]
    pns = conn.execute("SELECT COUNT(*) FROM pegawai WHERE status = 'PNS'").fetchone()[0]
    pppk = conn.execute("SELECT COUNT(*) FROM pegawai WHERE status = 'PPPK'").fetchone()[0]
    honorer = conn.execute("SELECT COUNT(*) FROM pegawai WHERE status = 'Honorer'").fetchone()[0]
    
    # Data Grafik Bidang
    bidang_rows = conn.execute('SELECT bidang, COUNT(*) as jumlah FROM pegawai GROUP BY bidang').fetchall()
    bidang_labels = [row['bidang'] for row in bidang_rows]
    bidang_counts = [row['jumlah'] for row in bidang_rows]
    
    conn.close()
    return render_template('dashboard.html', 
                           pegawai=pegawai, total=total, pns=pns, pppk=pppk, honorer=honorer,
                           bidang_labels=bidang_labels, bidang_counts=bidang_counts,
                           q=q, filter_bidang=filter_bidang)

@app.route('/tambah', methods=['POST'])
def tambah():
    if 'user' not in session:
        return redirect(url_for('login'))
    conn = get_db_connection()
    try:
        conn.execute('INSERT INTO pegawai (nip, nama, jabatan, bidang, golongan, status) VALUES (?, ?, ?, ?, ?, ?)',
                     (request.form['nip'], request.form['nama'], request.form['jabatan'],
                      request.form['bidang'], request.form['golongan'], request.form['status']))
        conn.commit()
        flash('Data pegawai berhasil ditambahkan!', 'success')
    except sqlite3.IntegrityError:
        flash('Gagal! NIP sudah terdaftar di sistem.', 'danger')
    finally:
        conn.close()
    return redirect(url_for('dashboard'))

@app.route('/edit/<int:id>', methods=['POST'])
def edit(id):
    if 'user' not in session:
        return redirect(url_for('login'))
    conn = get_db_connection()
    conn.execute('UPDATE pegawai SET nip=?, nama=?, jabatan=?, bidang=?, golongan=?, status=? WHERE id=?',
                 (request.form['nip'], request.form['nama'], request.form['jabatan'],
                  request.form['bidang'], request.form['golongan'], request.form['status'], id))
    conn.commit()
    conn.close()
    flash('Data pegawai berhasil diperbarui!', 'info')
    return redirect(url_for('dashboard'))

@app.route('/hapus/<int:id>')
def hapus(id):
    if 'user' not in session:
        return redirect(url_for('login'))
    conn = get_db_connection()
    conn.execute('DELETE FROM pegawai WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('Data pegawai telah dihapus.', 'warning')
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)

# Tambahkan rute ini di dalam app.py bersama route lainnya

@app.route('/detail/<int:id>')
def detail_pegawai(id):
    if 'user' not in session:
        return redirect(url_for('login'))
    conn = get_db_connection()
    pegawai = conn.execute('SELECT * FROM pegawai WHERE id = ?', (id,)).fetchone()
    conn.close()
    if not pegawai:
        flash('Data pegawai tidak ditemukan.', 'danger')
        return redirect(url_for('dashboard'))
    return render_template('detail.html', pegawai=pegawai)

@app.route('/slip-gaji/<int:id>')
def slip_gaji(id):
    if 'user' not in session:
        return redirect(url_for('login'))
    conn = get_db_connection()
    pegawai = conn.execute('SELECT * FROM pegawai WHERE id = ?', (id,)).fetchone()
    conn.close()
    if not pegawai:
        flash('Data pegawai tidak ditemukan.', 'danger')
        return redirect(url_for('dashboard'))
    
    # Simulasi perhitungan gaji berdasarkan Golongan
    gol = pegawai['golongan']
    gaji_pokok = 3500000
    if gol.startswith('III'):
        gaji_pokok = 4500000 if 'b' in gol or 'c' in gol or 'd' in gol else 4000000
    elif gol.startswith('IV'):
        gaji_pokok = 5500000
        
    tunjangan_jabatan = 1200000 if 'Kepala' in pegawai['jabatan'] or 'Koordinator' in pegawai['jabatan'] else 600000
    tunjangan_transport = 500000
    potongan = 150000
    total_gaji = (gaji_pokok + tunjangan_jabatan + tunjangan_transport) - potongan

    gaji_info = {
        'gaji_pokok': gaji_pokok,
        'tunjangan_jabatan': tunjangan_jabatan,
        'tunjangan_transport': tunjangan_transport,
        'potongan': potongan,
        'total_gaji': total_gaji
    }

    return render_template('slip_gaji.html', pegawai=pegawai, gaji=gaji_info)