# Simple LMS Backend

Backend sistem Learning Management System (LMS) sederhana yang dibangun menggunakan Django dan Django Ninja. Proyek ini dibuat untuk memenuhi tugas UAS, mencakup implementasi JWT Authentication, Role-Based Access Control (RBAC), Caching dengan Redis, dan Session Management.

## Fitur Utama

- Autentikasi menggunakan JWT (JSON Web Token) dengan masa berlaku 30 menit
- Role-Based Access Control (RBAC) dengan role: Admin, Dosen, dan Mahasiswa
- Integrasi Redis untuk Caching data kursus (TTL 15 menit)
- Integrasi Redis untuk Session Storage
- RESTful API dengan dokumentasi otomatis (OpenAPI/Swagger)
- Rate limiting untuk keamanan endpoint login
- Script testing otomatis untuk validasi persyaratan

## Persyaratan Sistem

- Python 3.10 atau lebih baru
- Redis Server (versi 7.0 atau lebih baru)

## Cara Instalasikan dan Menjalankan

Ikuti langkah-langkah berikut untuk menjalankan proyek di komputer lokal Anda.

### 1. Persiapan Environment

Buat dan aktifkan virtual environment agar dependensi proyek terisolasi.

```bash
# Membuat virtual environment
python -m venv venv

# Mengaktifkan virtual environment (Linux/macOS)
source venv/bin/activate

# Mengaktifkan virtual environment (Windows)
venv\Scripts\activate
```

Install pustaka Python yang dibutuhkan.

```bash
pip install -r requirements.txt
```

Atau install secara manual:

```bash
pip install django django-ninja pyjwt redis requests
```

### 2. Menjalankan Redis

Proyek ini membutuhkan server Redis yang berjalan untuk fungsi caching dan session. Anda dapat menggunakan Docker untuk menjalankannya.

```bash
# Menjalankan Redis menggunakan Docker Compose
docker-compose up -d
```
Pastikan Redis berjalan pada port standar 6379.

### 3. Migrasi Database

Siapkan database SQLite dan struktur tabel.

```bash
python manage.py migrate
```

### 4. Menjalankan Server Django

Jalankan server pengembangan Django pada port 8003 (sesuai konfigurasi test script).

```bash
python manage.py runserver 8003
```

Server akan aktif dan dapat diakses di http://localhost:8003.

## Cara Testing

Proyek ini menyertakan script testing otomatis (test_uas.py) yang dirancang untuk memvalidasi pemenuhan persyaratan UAS secara programatik. Script ini menguji fungsionalitas tanpa intervensi manual.

Jalankan script test pada terminal baru (pastikan server Django sudah berjalan):

```bash
python test_uas.py
```

Skrip ini akan melakukan serangkaian pengujian:
1.  **JWT Token Test**: Memvalidasi login, pembuatan token, dan penolakan token kadaluarsa/invalid.
2.  **RBAC Test**: Memvalidasi hak akses Dosen (bisa buat course) vs Mahasiswa (tidak bisa buat course).
3.  **Redis Cache Test**: Mengukur response time untuk membuktikan cache bekerja dan memvalidasi cache invalidation saat data berubah.
4.  **Redis Session Test**: Memastikan session disimpan di backend Redis.
5.  **HTTP Status Test**: Memvalidasi penggunaan kode status HTTP yang standar (200, 401, 403, 404).

Hasil test akan ditampilkan di terminal dengan indikator [PASS] atau [FAIL].

## Dokumentasi API

Dokumentasi API interaktif tersedia secara otomatis melalui Swagger UI.

-   **URL Dokumentasi**: http://localhost:8003/api/docs

### Daftar Endpoint Utama

**Autentikasi**
-   `POST /api/auth/register` : Mendaftarkan pengguna baru (default role: student)
-   `POST /api/auth/login` : Masuk dan mendapatkan Access Token JWT

**LMS (Learning Management System)**
-   `GET /api/lms/courses` : Mengambil daftar kursus (Didukung Redis Cache)
-   `POST /api/lms/courses` : Membuat kursus baru (Hanya Dosen/Admin)
-   `GET /api/lms/courses/{course_id}` : Mengambil detail kursus
-   `POST /api/lms/assignments` : Membuat tugas baru (Hanya Dosen/Admin)
-   `POST /api/lms/submissions` : Mengumpulkan tugas (Hanya Mahasiswa)

**Utilities**
-   `GET /api/lms/test-session` : Endpoint untuk memverifikasi penyimpanan session di Redis

## Struktur Proyek

Berikut adalah struktur direktori utama proyek:

```text
.
├── docker-compose.yml   # Konfigurasi Docker untuk layanan Redis
├── manage.py            # Utility baris perintah Django
├── test_uas.py          # Script pengujian otomatis untuk validasi UAS
├── requirements.txt     # Daftar dependensi paket Python (opsional)
├── lms/                 # Aplikasi utama LMS
│   ├── api.py           # Definisi API Endpoints dan Logic
│   ├── models.py        # Definisi Model Database (User, Course, dll)
│   ├── schemas.py       # Pydantic Schemas untuk validasi request/response
│   ├── auth_utils.py    # Utility untuk pembuatan dan validasi JWT
│   └── rbac.py          # Decorator untuk Role-Based Access Control
└── simple_lms/          # Konfigurasi Project Django
    ├── settings.py      # Pengaturan project (Database, Redis, Apps)
    └── urls.py          # Routing URL tingkat project
```
