# 📘 STAR ASN BOT BOT
**Otomatisasi Presensi STAR ASN – Lengkap & Modern**  
*Kementerian Imigrasi dan Pemasyarakatan Republik Indonesia*

## 📌 Tentang Aplikasi
**STAR ASN BOT** adalah alat otomatisasi untuk melakukan presensi (absensi) di platform STAR ASN. Script ini menggabungkan semua fitur dari berbagai versi sebelumnya menjadi satu paket lengkap:

- ✅ Dukungan satu akun maupun banyak akun (multi‑akun)
- ✅ WAF Bypass menggunakan `undetected-chromedriver`
- ✅ Penjadwalan presensi masuk dan pulang otomatis
- ✅ Kalender aktivitas dengan ekspor ke CSV
- ✅ Manajemen wordlist akun (tambah/hapus)
- ✅ Mode headless untuk eksekusi background
- ✅ Screenshot error otomatis untuk debugging

## 🚀 Fitur Unggulan


https://github.com/user-attachments/assets/ed5ac608-33e6-43e1-bf0b-b9d771561fc3


| Fitur | Keterangan |
|---|---|
| **Single Akun** | Presensi masuk, pulang, atau auto untuk satu akun (bisa dengan atau tanpa headless). |
| **Multi Akun** | Proses presensi untuk banyak akun sekaligus dari file `accounts.txt`. |
| **WAF Bypass** | Menggunakan `undetected-chromedriver` untuk melewati tantangan WAF. Jika tidak tersedia, otomatis fallback ke Selenium biasa. |
| **Penjadwalan** | Tentukan jam masuk dan jam pulang, bot akan menunggu dan menjalankan presensi tepat waktu. |
| **Kalender & CSV** | Tampilkan rekap presensi harian dalam bentuk tabel, dan ekspor ke file CSV. |
| **Manajemen Akun**| Lihat, tambah, atau hapus akun dari wordlist melalui menu interaktif. |
| **Headless** | Jalankan tanpa GUI (cocok untuk server/penjadwalan). |
| **Error Handling**| Screenshot halaman saat terjadi error disimpan sebagai `error_YYYYMMDD_HHMMSS.png`. |

## 📦 Persyaratan Sistem
- Python 3.7 atau lebih baru
- Google Chrome (versi terbaru)
- Koneksi internet

## 🔧 Instalasi
1. Clone atau download repository ini (atau salin file `star_asn_bot_BOT.py`).
2. Install dependensi:
   ```bash
   pip install selenium webdriver-manager undetected-chromedriver
   ```
   > ⚠️ **Catatan:** Jika `undetected-chromedriver` gagal diinstall, script akan tetap berjalan dengan Selenium biasa (resiko terdeteksi WAF lebih tinggi).
3. Jalankan script:
   ```bash
   python star_asn_bot_BOT.py
   ```

## 🧭 Panduan Penggunaan
### Menu Utama
Setelah dijalankan, Anda akan disuguhi menu interaktif dengan pilihan:
```text
[1]  Presensi Masuk (Single)
[2]  Presensi Pulang (Single)
[3]  Auto Masuk+Pulang (Single)
[4]  Headless Auto (Single)
[5]  Setel Akun Manual (Single)
[6]  Kalender Aktivitas + CSV
[7]  Jadwalkan Presensi
[8]  Multi-Akun: Presensi Masuk
[9]  Multi-Akun: Presensi Pulang
[10] Multi-Akun: Auto
[11] Multi-Akun: Headless Auto
[12] Kelola Wordlist Akun
[13] Bantuan
[0]  Keluar
```

#### 1–4: Single Akun
- Gunakan akun yang sudah diset (default atau melalui menu 5).
- **Masuk** hanya melakukan presensi masuk.
- **Pulang** hanya presensi pulang.
- **Auto** akan melakukan masuk jika belum, dan pulang jika belum.
- **Headless Auto** sama seperti Auto, tetapi tanpa menampilkan browser.

#### 5: Setel Akun Manual
- Ubah username dan password untuk mode single akun. Kosongkan input jika tidak ingin mengubah.

#### 6: Kalender Aktivitas + CSV
- Menampilkan riwayat presensi dalam tabel.
- Anda dapat mengekspor data ke file CSV.

#### 7: Jadwalkan Presensi
- Masukkan jam masuk dan jam pulang (format HH:MM, 24 jam).
- Bot akan berjalan di mode *headless* dan menunggu hingga jam yang ditentukan, lalu melakukan presensi secara otomatis.

#### 8–11: Multi-Akun
- Membaca daftar akun dari file `accounts.txt` (format: `username,password` per baris).
- Proses semua akun secara berurutan dengan jeda antar akun (default 3 detik).
- Hasil rekap ditampilkan dan disimpan ke CSV.

#### 12: Kelola Wordlist
- Lihat daftar akun yang tersimpan.
- Tambah akun baru atau hapus akun berdasarkan nomor urut.

#### 13: Bantuan
- Menampilkan panduan singkat.

## 📁 Struktur File
```text
.
├── star_asn_bot_BOT.py        # Script utama
├── accounts.txt               # Daftar akun (dibuat otomatis jika belum ada)
├── rekap_presensi_*.csv       # Hasil ekspor kalender
├── multi_results_*.csv        # Rekap hasil multi-akun
└── error_*.png                # Screenshot saat terjadi error
```

## 🛠️ Konfigurasi Lanjutan
Anda dapat mengubah beberapa variabel di awal script (bagian `# KONFIGURASI`):

| Variabel | Deskripsi |
|---|---|
| `LOGIN_URL` | URL halaman login STAR ASN |
| `DASHBOARD_URL` | URL dashboard setelah login |
| `LOCATION` | Koordinat lokasi presensi (default Rutan Cipinang) |
| `WORDLIST_FILE` | Nama file wordlist |
| `DELAY_BETWEEN_ACCOUNTS` | Jeda detik antar akun pada mode multi |

## ❗ Troubleshooting

**1. Error `selenium` atau `webdriver-manager` tidak ditemukan**
- Install dependensi:
  ```bash
  pip install selenium webdriver-manager
  ```

**2. WAF Challenge tidak selesai**
- Pastikan `undetected-chromedriver` terinstall.
- Jika tetap gagal, script akan otomatis fallback ke Selenium biasa, namun mungkin tetap terdeteksi WAF. Coba jalankan tanpa *headless* agar bisa menyelesaikan challenge secara manual.

**3. CAPTCHA PoW tidak selesai**
- Script akan mencoba reload dan menunggu hingga CAPTCHA selesai (maksimal 120 detik).
- Jika terus gagal, periksa koneksi internet atau coba akses langsung melalui browser untuk memastikan tidak ada blokir.

**4. Element tidak ditemukan / tidak interaktif**
- Script sudah dilengkapi dengan `WebDriverWait` dan fallback JavaScript click.
- Screenshot akan disimpan untuk membantu analisis.

## 📄 Lisensi
Script ini dibuat untuk keperluan internal dan edukasi. Gunakan dengan bijak dan sesuai dengan kebijakan yang berlaku di institusi Anda.

## 🙏 Kontribusi
Jika Anda menemukan bug atau memiliki saran perbaikan, silakan buat *issue* atau *pull request* di repository.

**Selamat menggunakan STAR ASN BOT BOT!** 🎉
