import os
import random
import sqlite3
from flask import Flask, flash, redirect, render_template, request, session, url_for

app = Flask(__name__)
app.secret_key = 'kunci_rahasia_dishub_2026'
DB_NAME = 'pegawai_dishub.db'


def get_db_connection():
  conn = sqlite3.connect(DB_NAME)
  conn.row_factory = sqlite3.Row
  return conn


def init_db():
  conn = get_db_connection()
  cursor = conn.cursor()
  cursor.execute('''
        CREATE TABLE IF NOT EXISTS pegawai (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nip TEXT UNIQUE NOT NULL,
            nama TEXT NOT NULL,
            jenis_kelamin TEXT NOT NULL,
            pangkat_golongan TEXT NOT NULL,
            jabatan TEXT NOT NULL,
            unit_kerja TEXT NOT NULL,
            status_pegawai TEXT NOT NULL
        )
    ''')
  cursor.execute('SELECT COUNT(*) FROM pegawai')
  count = cursor.fetchone()[0]

  if count == 0:
    nama_depan = [
        'Ahmad',
        'Budi',
        'Siti',
        'Dewi',
        'Rizky',
        'Andi',
        'Putri',
        'Hendra',
        'Yusuf',
        'Rina',
        'Agus',
        'Fajar',
        'Nurul',
        'Dian',
        'Eko',
        'Sri',
        'Wahyu',
        'Indra',
        'Maya',
        'Taufik',
    ]
    nama_belakang = [
        'Santoso',
        'Wijaya',
        'Pratama',
        'Kusuma',
        'Saputra',
        'Hidayat',
        'Nugroho',
        'Permana',
        'Ramadhan',
        'Utami',
    ]
    pangkat_list = [
        'Pembina (IV/a)',
        'Penata Tk. I (III/d)',
        'Penata (III/c)',
        'Penata Muda Tk. I (III/b)',
        'Penata Muda (III/a)',
        'Golongan IX (PPPK)',
    ]
    jabatan_list = [
        'Kepala Dinas Perhubungan',
        'Sekretaris Dinas',
        'Kepala Bidang Lalu Lintas',
        'Penguji Kendaraan Bermotor',
        'Petugas Dalops',
        'Analis Kebijakan Transportasi',
        'Staf Administrasi',
    ]
    unit_list = [
        'Sekretariat',
        'Bidang Lalu Lintas',
        'Bidang Angkutan Jalan',
        'UPTD Pengujian Kendaraan Bermotor (KIR)',
    ]

    data_dummy = []
    used_nips = set()
    for i in range(50):
      while True:
        nip = f"{random.randint(1970,1998)}{random.randint(1,12):02d}{random.randint(1,28):02d}{random.randint(2000,2024)}{random.randint(1,12):02d}{random.choice(['1','2'])}{random.randint(1,999):03d}"
        if nip not in used_nips:
          used_nips.add(nip)
          break
      jk = 'Laki-laki' if nip[-4] == '1' else 'Perempuan'
      nama = f'{random.choice(nama_depan)} {random.choice(nama_belakang)}'
      jabatan = (
          'Kepala Dinas Perhubungan'
          if i == 0
          else random.choice(jabatan_list)
      )
      pangkat = (
          'Pembina Utama Muda (IV/c)' if i == 0 else random.choice(pangkat_list)
      )
      unit = 'Sekretariat' if i == 0 else random.choice(unit_list)
      status = 'PPPK' if 'PPPK' in pangkat else 'PNS'
      data_dummy.append((nip, nama, jk, pangkat, jabatan, unit, status))

    cursor.executemany(
        '''
            INSERT INTO pegawai (nip, nama, jenis_kelamin, pangkat_golongan, jabatan, unit_kerja, status_pegawai)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''',
        data_dummy,
    )
  conn.commit()
  conn.close()


init_db()


@app.route('/login', methods=['GET', 'POST'])
def login():
  if request.method == 'POST':
    if (
        request.form['username'] == 'admin'
        and request.form['password'] == 'dishub2026'
    ):
      session['logged_in'] = True
      session['username'] = 'Admin Dishub'
      return redirect(url_for('index'))
    flash('Username atau Password salah!', 'danger')
  return render_template('login.html')


@app.route('/logout')
def logout():
  session.clear()
  return redirect(url_for('login'))


@app.route('/')
def index():
  if not session.get('logged_in'):
    return redirect(url_for('login'))
  keyword = request.args.get('q', '')
  conn = get_db_connection()
  query = 'SELECT * FROM pegawai WHERE nama LIKE ? OR nip LIKE ?'
  pegawai_list = conn.execute(query, (f'%{keyword}%', f'%{keyword}%')).fetchall()
  total_pegawai = conn.execute('SELECT COUNT(*) FROM pegawai').fetchone()[0]
  total_pns = conn.execute(
      "SELECT COUNT(*) FROM pegawai WHERE status_pegawai = 'PNS'"
  ).fetchone()[0]
  total_pppk = conn.execute(
      "SELECT COUNT(*) FROM pegawai WHERE status_pegawai = 'PPPK'"
  ).fetchone()[0]
  conn.close()
  return render_template(
      'index.html',
      pegawai_list=pegawai_list,
      total_pegawai=total_pegawai,
      total_pns=total_pns,
      total_pppk=total_pppk,
      keyword=keyword,
  )


@app.route('/tambah', methods=['POST'])
def tambah():
  if not session.get('logged_in'):
    return redirect(url_for('login'))
  try:
    conn = get_db_connection()
    conn.execute(
        '''
            INSERT INTO pegawai (nip, nama, jenis_kelamin, pangkat_golongan, jabatan, unit_kerja, status_pegawai)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''',
        (
            request.form['nip'],
            request.form['nama'],
            request.form['jenis_kelamin'],
            request.form['pangkat_golongan'],
            request.form['jabatan'],
            request.form['unit_kerja'],
            request.form['status_pegawai'],
        ),
    )
    conn.commit()
    conn.close()
    flash('Data pegawai berhasil ditambahkan!', 'success')
  except:
    flash('Gagal: NIP sudah terdaftar!', 'danger')
  return redirect(url_for('index'))


@app.route('/hapus/<int:id>')
def hapus(id):
  if not session.get('logged_in'):
    return redirect(url_for('login'))
  conn = get_db_connection()
  conn.execute('DELETE FROM pegawai WHERE id = ?', (id,))
  conn.commit()
  conn.close()
  flash('Data berhasil dihapus.', 'warning')
  return redirect(url_for('index'))


if __name__ == '__main__':
  app.run(debug=True)