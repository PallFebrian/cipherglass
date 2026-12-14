# CipherGlass Desktop — Multimedia Security

Aplikasi praktikum kriptografi berbasis Python dengan antarmuka desktop Light Minimal (putih-biru). Enkripsi hibrida RSA-2048 OAEP (SHA-256) dan AES-256-GCM untuk dokumen, gambar, video, audio, serta teks.

![Referensi antarmuka V4.1 (web)](docs/dashboard.png)

## Fitur V4.1 Desktop

- Enkripsi dan dekripsi batch (1–10 file per operasi, 10.000.000 byte per file asli).
- Pemilihan banyak file dan drag-and-drop, daftar ukuran, progress, status serta SHA-256 per file.
- Satu pasangan kunci RSA digunakan untuk satu batch; file diproses satu per satu. Jika file gagal, file lain tetap diproses.
- Durasi RSA/AES per file diukur dengan `time.perf_counter()` di Python, termasuk parsing kunci dan metadata. Total kriptografi menjumlahkan operasi sukses. Waktu batch diukur dengan `performance.now()` di browser, mencakup pembacaan, transfer lokal dan proses, sebelum pembuatan ZIP dan unduhan. Durasi pembuatan pasangan kunci juga ditampilkan.
- Unduhan hasil per file atau satu ZIP tanpa kompresi; jika hanya satu file berhasil, unduhan otomatis. Simpan hasil sebelum pindah halaman atau refresh.
- Kompatibel dengan format `.rsa` RSA Multimedia / CipherGlass V2. File PDF-only dari versi lebih lama bukan format yang sama.
- Antarmuka putih-biru dengan sidebar dan gradasi lembut, halaman Enkripsi sebagai tampilan awal, menu Riwayat dan Pengaturan serta pilihan mode terang/gelap, ikon garis SVG lokal, tombol hapus satu file atau semua file sebelum diproses, tanpa koneksi eksternal.

## Menjalankan GUI desktop di Windows / VS Code

Project ini merupakan salinan terpisah dari V4.1 web. Desain V4.1 dan algoritma kriptografi dipertahankan. Edisi desktop menambahkan dialog penyimpanan native, notifikasi, auto-scroll, dan peringatan ukuran file. `desktop.py` menampilkan antarmuka tersebut melalui PyWebView dengan Microsoft Edge WebView2. Server loopback memakai port kosong otomatis, bukan port tetap 8765, dan berhenti saat jendela ditutup. Tidak perlu membuka browser eksternal.

Prasyarat: Python 3.11 atau 3.12 direkomendasikan, Windows 10/11, Microsoft Edge WebView2 Runtime (biasanya sudah tersedia). Buka folder ini di VS Code, kemudian jalankan:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-desktop.txt
.\.venv\Scripts\python.exe desktop.py
```

Setelah instalasi pertama, cukup jalankan perintah terakhir atau klik dua kali `Run_CipherGlass.bat`. Jika instalasi pywebview gagal di versi Python yang dipakai, coba Python 3.12 dan buat ulang environment. Jika runtime WebView2 belum tersedia, instal dari https://developer.microsoft.com/microsoft-edge/webview2/.

Hasil disimpan melalui dialog Save As native PyWebView, tanpa membuka PDF di dalam jendela aplikasi. Pilih nama baru jika file sudah ada. Simpan ZIP pasangan kunci dan hasil dekripsi di luar repo. Tutup jendela untuk menghentikan aplikasi. Tidak perlu mematikan server web pada folder project lama.

Folder ini masih berupa source code Python, bukan installer atau EXE. `app.py` tetap tersedia sebagai backend (jangan jalankan untuk mode desktop).

## Penggunaan

1. RSA Key: buat pasangan kunci dengan password minimal 8 karakter. Ekstrak ZIP kunci di folder aman (jangan masuk GitHub).
2. Enkripsi: pilih 1–10 file dari `examples/` atau file sendiri dengan Ctrl saat memilih. Pilih public.pem dan klik Enkripsi file. Unduh semua hasil dalam ZIP atau satu per satu.
3. Dekripsi: ekstrak ZIP hasil enkripsi dahulu; pilih file `.rsa`, private.pem dan password yang sesuai. Klik Mulai dekripsi. Unduh hasil dan bandingkan SHA-256 dengan hash sebelum enkripsi.

![Enkripsi beberapa file](docs/enkripsi.png)

![Hasil dan waktu proses](docs/hasil-batch.png)

## Algoritma

Kunci AES acak 256-bit dan nonce 96-bit dibuat untuk setiap file. RSA-OAEP mengenkripsi kunci AES; AES-GCM mengenkripsi nama dan isi file serta mengautentikasi header. Dekripsi membuka kunci AES menggunakan RSA private key lalu memverifikasi tag AES-GCM sebelum mengembalikan isi file. RSA tidak mengenkripsi seluruh file secara langsung. SHA-256 menampilkan hash isi asli untuk perbandingan integritas, bukan pengganti autentikasi GCM.

## Struktur

```
desktop.py       # launcher GUI Windows
desktop_save.py  # dialog simpan native dan validasi data
Run_CipherGlass.bat # shortcut menjalankan GUI
requirements-desktop.txt # dependensi desktop
app.py           # server HTTP lokal dan pengukuran waktu
crypto_core.py   # logika kriptografi dan format file
web/             # HTML, CSS, JavaScript, batch dan ZIP
tests/           # unit test kriptografi, launcher, dan penyimpanan
examples/        # lima file contoh
docs/            # screenshot dan catatan pengujian
```

## Pengujian

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

17 pengujian otomatis lulus pada lingkungan Linux pengembangan: 11 tes kriptografi, 1 tes launcher/API, 5 tes bridge penyimpanan dengan dialog simulasi. Pada versi sebelum patch, 12 tes lulus pada laptop Windows pengguna. Patch penyimpanan native masih perlu diuji langsung pada Windows/WebView2. Screenshot pada README adalah referensi antarmuka V4.1, bukan tangkapan GUI native setelah patch. Lihat `docs/final-test-results.txt`.

## Keamanan dan batasan

Server hanya bind ke 127.0.0.1, memeriksa Host, Origin, dan token sesi. Tidak ada upload ke internet. File asli tidak dihapus. Hasil ZIP dekripsi berisi data plaintext, sehingga harus disimpan dengan aman. Semua hasil berada dalam memori browser sementara. Ekstensi diperiksa, bukan validitas internal format media. Jangan commit kunci, data pribadi, hasil enkripsi/dekripsi, atau `.venv`. Ini prototipe akademik, belum diaudit untuk produksi.
