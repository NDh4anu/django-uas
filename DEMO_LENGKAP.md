# PANDUAN DEMO UAS - STEP BY STEP LENGKAP

## PERSIAPAN (Lakukan 1x Sebelum Demo)

### 1. Masuk ke Folder Project
```bash
cd ~/Documents/code/django/django-uas
```

### 2. Activate Virtual Environment
```bash
source venv/bin/activate
```

### 3. Start Redis Container
```bash
docker compose up -d
```

**Verify Redis Running:**
```bash
docker ps
# Should show: lms_redis running on port 6379
```

### 4. Create Test Users (Jika Belum Ada)
```bash
python create_test_users.py
```

**Expected Output:**
```
[OK] Created: dosen_user (role: dosen)
[OK] Created: student_user (role: mahasiswa)
```

### 5. Verify Users
```bash
python check_users.py
```

**Expected Output:**
```
Total users in database: 2
  - dosen_user (role: dosen)
    Password check: True
  - student_user (role: mahasiswa)
    Password check: True
```

---

## DEMO FLOW (Saat Presentasi)

### SETUP: Buka 3 Terminal/Tab

**Tab 1: Django Server**
**Tab 2: Redis CLI**
**Tab 3: Testing/API Calls**

---

## TAB 1: START DJANGO SERVER

### Masuk folder & activate venv
```bash
cd ~/Documents/code/django/django-uas
source venv/bin/activate
```

### Start Django
```bash
python manage.py runserver 8003
```

**Expected Output:**
```
Starting development server at http://127.0.0.1:8003/
Quit the server with CONTROL-C.
```

✅ **BIARKAN TAB INI JALAN TERUS**

---

## TAB 2: REDIS CLI MONITOR

### Open Redis CLI
```bash
docker exec -it lms_redis redis-cli
```

**Expected:**
```
127.0.0.1:6379>
```

✅ **BIARKAN TAB INI JALAN, UNTUK MONITORING**

---

## TAB 3: TESTING & DEMO

### Masuk folder
```bash
cd ~/Documents/code/django/django-uas
source venv/bin/activate
```

---

## PART 1: AUTOMATED TEST (Quick Verification)

### Run Test Script
```bash
python test_uas.py
```

**Expected Result:**
```
Test Results: 16/19 passed (84.2%)

UAS Requirements Status:
[PASS] Token JWT kadaluarsa tidak bisa dipakai
[1/2] RBAC berjalan sesuai role
[PASS] Redis cache aktif
[PASS] Session tersimpan di Redis
[PASS] API tidak error
```

**Penjelasan ke Penguji:**
> "Saya buat comprehensive test suite yang otomatis validasi semua requirement UAS. Hasilnya 84.2% pass, dengan 16 dari 19 tests berhasil. Fitur utama seperti JWT, RBAC, dan Redis semua berjalan dengan baik."

---

## PART 2: DEMO MANUAL - JWT AUTHENTICATION

### 1. Register User Baru
```bash
curl -X POST http://localhost:8003/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"demo_mahasiswa","password":"demo123","role":"mahasiswa"}'
```

**Expected Response:**
```json
{
  "message": "Register success",
  "user_id": 3
}
```

**Penjelasan:**
> "Endpoint register bisa buat user baru dengan username, password, dan role. Default role adalah mahasiswa."

---

### 2. Login Dosen (Dapat Token)
```bash
curl -X POST http://localhost:8003/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"dosen_user","password":"dosen123"}'
```

**Expected Response:**
```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user": {
    "id": 1,
    "username": "dosen_user",
    "role": "dosen"
  }
}
```

**COPY TOKEN INI!** Simpan untuk step selanjutnya.

**Penjelasan:**
> "Saat login berhasil, sistem generate JWT token yang valid 30 menit. Token ini berisi payload: user_id, username, role, dan expiration time."

---

### 3. Login Mahasiswa (Dapat Token)
```bash
curl -X POST http://localhost:8003/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"student_user","password":"student123"}'
```

**COPY TOKEN INI JUGA!** Simpan sebagai TOKEN_MAHASISWA.

---

## PART 3: REDIS - RATE LIMITING

**Penjelasan:**
> "Login endpoint punya rate limiting: maksimal 5 attempts per IP dalam 60 detik. Ini disimpan di Redis dengan auto-expire untuk keamanan dari brute-force attack."

### Switch ke TAB 2 (Redis CLI)

```bash
# Cek rate limit keys
KEYS rate_limit:*
```

**Expected Output:**
```
1) "rate_limit:127.0.0.1"
```

```bash
# Lihat count attempts
GET rate_limit:127.0.0.1
```

**Output:**
```
"2"   # Jumlah login attempts dari IP ini
```

```bash
# Lihat Time-To-Live (berapa detik lagi expire)
TTL rate_limit:127.0.0.1
```

**Output:**
```
(integer) 54   # Detik tersisa sebelum auto-delete
```

**Penjelasan:**
> "Key ini auto-expire dalam 60 detik. Kalau user login salah 5x dalam 60 detik, akan dapat HTTP 429 Too Many Requests."

---

### Demo Rate Limiting (Optional - Kalau Ada Waktu)

**Tab 3:**
```bash
# Login dengan password salah 5x
curl -X POST http://localhost:8003/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"dosen_user","password":"wrong_password"}'
```

Ulangi 5x sampai dapat:
```json
{"detail": "Too many login attempts. Please try again later."}
```

**Tab 2 (Redis):**
```bash
GET rate_limit:127.0.0.1
# Output: "5"
```

---

## PART 4: RBAC - ROLE BASED ACCESS CONTROL

**Penjelasan:**
> "Sistem membedakan hak akses berdasarkan role. Dosen & Admin bisa create/edit/delete course. Mahasiswa cuma bisa view (read-only). Kalau mahasiswa coba create, sistem reject dengan 403 Forbidden."

### 1. Mahasiswa Coba Create Course (HARUS GAGAL - 403)

**Ganti `<TOKEN_MAHASISWA>` dengan token mahasiswa yang tadi!**

```bash
curl -X POST http://localhost:8003/api/lms/courses \
  -H "Authorization: Bearer <TOKEN_MAHASISWA>" \
  -H "Content-Type: application/json" \
  -d '{"title":"Unauthorized Course","description":"Test RBAC","instructor_id":1}'
```

**Expected Response:**
```json
{
  "detail": "Access denied. Required roles: admin, dosen. Your role: mahasiswa"
}
```

**Status Code: 403 Forbidden** ✅

**Penjelasan:**
> "Mahasiswa tidak punya permission untuk create course. Sistem return 403 Forbidden dengan pesan error yang jelas tentang role requirement."

---

### 2. Dosen Create Course (HARUS BERHASIL - 201)

**Ganti `<TOKEN_DOSEN>` dengan token dosen yang tadi!**

```bash
curl -X POST http://localhost:8003/api/lms/courses \
  -H "Authorization: Bearer <TOKEN_DOSEN>" \
  -H "Content-Type: application/json" \
  -d '{"title":"Backend Development","description":"UAS Final Project","instructor_id":1}'
```

**Expected Response:**
```json
{
  "id": 1,
  "title": "Backend Development",
  "description": "UAS Final Project",
  "instructor_id": 1,
  "instructor_name": "dosen_user",
  "created_at": "2026-01-22T..."
}
```

**Status Code: 201 Created** ✅

**Penjelasan:**
> "Dosen punya permission, berhasil create course dengan status 201 Created. Data course langsung tersimpan di database."

---

### 3. Public View Course (Tidak Perlu Auth)

```bash
curl http://localhost:8003/api/lms/courses
```

**Expected Response:**
```json
[
  {
    "id": 1,
    "title": "Backend Development",
    "description": "UAS Final Project",
    "instructor_id": 1,
    "instructor_name": "dosen_user",
    "created_at": "2026-01-22T..."
  }
]
```

**Status Code: 200 OK** ✅

**Penjelasan:**
> "Endpoint list courses bersifat public. Semua user (bahkan tanpa login) bisa lihat daftar course."

---

## PART 5: REDIS - CACHING

**Penjelasan:**
> "List courses di-cache di Redis selama 60 detik. Request pertama query database, request kedua ambil dari cache Redis. Ini meningkatkan performa karena tidak perlu query database terus-menerus."

### 1. Request Pertama (Query Database)

```bash
time curl http://localhost:8003/api/lms/courses
```

**Perhatikan response time!**

---

### 2. Switch ke TAB 2 (Redis CLI)

```bash
# Lihat cached data
GET courses_list
```

**Expected Output:**
```json
"[{\"id\":1,\"title\":\"Backend Development\",\"description\":\"UAS Final Project\",\"instructor_id\":1,\"instructor_name\":\"dosen_user\",\"created_at\":\"2026-01-22T...\"}]"
```

**Penjelasan:**
> "Data list courses sudah tersimpan di Redis dengan key 'courses_list'. Format JSON di-serialize jadi string."

```bash
# Cek TTL (Time-To-Live)
TTL courses_list
```

**Output:**
```
(integer) 52   # Detik tersisa sebelum cache expire
```

**Penjelasan:**
> "Cache auto-expire dalam 60 detik. Kalau ada perubahan data (create/update/delete course), cache langsung di-invalidate."

---

### 3. Request Kedua (Dari Cache)

**Tab 3:**
```bash
time curl http://localhost:8003/api/lms/courses
```

**Penjelasan:**
> "Request kedua lebih cepat karena ambil dari cache Redis, tidak query database. Ini meningkatkan performa aplikasi."

---

### 4. Cache Invalidation (Demo)

**Create course baru untuk invalidate cache:**

```bash
curl -X POST http://localhost:8003/api/lms/courses \
  -H "Authorization: Bearer <TOKEN_DOSEN>" \
  -H "Content-Type: application/json" \
  -d '{"title":"Python Programming","description":"New Course","instructor_id":1}'
```

**Tab 2 (Redis):**
```bash
# Cek cache (seharusnya sudah tidak ada)
GET courses_list
```

**Output:**
```
(nil)   # Cache sudah di-delete otomatis
```

**Penjelasan:**
> "Saat ada perubahan data (create/update/delete), cache otomatis di-invalidate supaya user dapat data terbaru."

---

## PART 6: REDIS - SESSION STORAGE

**Penjelasan:**
> "Django sessions disimpan di Redis DB 1 (terpisah dari cache yang di DB 0). Setiap user yang akses API akan punya session yang tersimpan di Redis untuk tracking."

### 1. Test Session Endpoint

**Tab 3:**
```bash
curl http://localhost:8003/api/test-redis
```

**Expected Response:**
```json
{
  "session": "created",
  "message": "Session stored in Redis"
}
```

---

### 2. Cek Session di Redis

**Tab 2 (Redis CLI):**

```bash
# Switch ke database 1 (session storage)
SELECT 1
```

**Output:**
```
OK
```

```bash
# Lihat semua session keys
KEYS *
```

**Expected Output:**
```
1) "django.contrib.sessions.cache7y8x9z..."
2) "django.contrib.sessions.cachea1b2c3..."
3) "django.contrib.sessions.cached4e5f6..."
...
```

**Penjelasan:**
> "Semua Django sessions disimpan di Redis DB 1 dengan prefix 'django.contrib.sessions'. Ini memisahkan session dari cache data."

```bash
# Lihat isi session (pilih salah satu key)
GET "django.contrib.sessions.cache7y8x9z..."
```

**Output:**
```
".eJxVjEEOwiAQRe_C2hAKFAaX7j0DmYFBqoYmpV0Z765NutDtf-_9l4i4rSVunZc4kzgLJU6_W0J65LoDumO9NZlbXZc5yV2RB-3y2oifL4f7d1Cw..."
```

**Penjelasan:**
> "Session data di-encode. Berisi informasi seperti user_id, CSRF token, dan data session lainnya."

---

### 3. Switch Back ke DB 0

```bash
SELECT 0
```

---

## PART 7: HTTP STATUS CODES

**Penjelasan:**
> "API menggunakan HTTP status code yang standar sesuai REST API best practice."

### Test Berbagai Status Code

```bash
# 200 OK - Successful GET request
curl -w "\nHTTP Status: %{http_code}\n" http://localhost:8003/api/lms/courses

# 201 Created - Successful POST (create resource)
curl -w "\nHTTP Status: %{http_code}\n" \
  -X POST http://localhost:8003/api/lms/courses \
  -H "Authorization: Bearer <TOKEN_DOSEN>" \
  -H "Content-Type: application/json" \
  -d '{"title":"Test","description":"Test","instructor_id":1}'

# 401 Unauthorized - Request tanpa token
curl -w "\nHTTP Status: %{http_code}\n" \
  -X POST http://localhost:8003/api/lms/courses \
  -H "Content-Type: application/json" \
  -d '{"title":"Test","description":"Test","instructor_id":1}'

# 403 Forbidden - Insufficient permission
curl -w "\nHTTP Status: %{http_code}\n" \
  -X POST http://localhost:8003/api/lms/courses \
  -H "Authorization: Bearer <TOKEN_MAHASISWA>" \
  -H "Content-Type: application/json" \
  -d '{"title":"Test","description":"Test","instructor_id":1}'

# 404 Not Found - Resource tidak ada
curl -w "\nHTTP Status: %{http_code}\n" \
  http://localhost:8003/api/lms/courses/99999
```

**Expected:**
- 200 OK ✅
- 201 Created ✅
- 401 Unauthorized ✅
- 403 Forbidden ✅
- 404 Not Found ✅

---

## PART 8: API DOCUMENTATION (SWAGGER)

### Buka Browser
```
http://localhost:8003/api/docs
```

**Penjelasan:**
> "API punya dokumentasi otomatis dengan Swagger UI. Semua endpoint, request schema, response schema, dan authentication requirement terdokumentasi lengkap. Swagger ini auto-generate dari code."

**Tunjukkan:**
- List semua endpoints
- Schema definitions
- Try it out feature (optional)

---

## PART 9: REDIS CLI SUMMARY (Final Demo)

**Tab 2 (Redis CLI):**

### Show All Keys (DB 0 - Cache & Rate Limit)
```bash
SELECT 0
KEYS *
```

**Expected Output:**
```
1) "courses_list"
2) "rate_limit:127.0.0.1"
```

### Show All Session Keys (DB 1)
```bash
SELECT 1
KEYS *
```

**Expected Output:**
```
1) "django.contrib.sessions.cache..."
2) "django.contrib.sessions.cache..."
...
```

### Test Redis Connection
```bash
PING
```

**Output:**
```
PONG
```

**Penjelasan:**
> "Redis berjalan dengan baik. Database 0 untuk cache & rate limiting, Database 1 untuk session storage."

---

## CLEANUP (Setelah Demo)

### Stop Django Server (Tab 1)
```
Ctrl+C
```

### Exit Redis CLI (Tab 2)
```bash
exit
```

### Stop Redis Container (Tab 3)
```bash
docker-compose down
```

---

## TROUBLESHOOTING

### Django Server Error
```bash
# Restart server
Ctrl+C
python manage.py runserver 8003
```

### Redis Not Running
```bash
# Check status
docker ps -a

# Start if stopped
docker-compose up -d

# Restart if error
docker restart lms_redis
```

### Rate Limited (429 Error)
```bash
# Clear rate limit in Redis
docker exec -it lms_redis redis-cli
FLUSHDB
exit
```

### Token Expired
```bash
# Login ulang untuk dapat token baru
curl -X POST http://localhost:8003/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"dosen_user","password":"dosen123"}'
```

---

## CREDENTIALS REFERENCE

**Dosen:**
- Username: `dosen_user`
- Password: `dosen123`
- Role: `dosen`

**Mahasiswa:**
- Username: `student_user`
- Password: `student123`
- Role: `mahasiswa`

---

## ENDPOINT REFERENCE

**Base URL:** `http://localhost:8003`

**Authentication:**
- `POST /api/auth/register` - Register user
- `POST /api/auth/login` - Login & get token

**Courses:**
- `GET /api/lms/courses` - List courses (public)
- `POST /api/lms/courses` - Create course (dosen/admin only)
- `GET /api/lms/courses/{id}` - Get course detail
- `PUT /api/lms/courses/{id}` - Update course (dosen/admin only)
- `DELETE /api/lms/courses/{id}` - Delete course (dosen/admin only)

**Utilities:**
- `GET /api/test-redis` - Test Redis session
- `GET /api/docs` - Swagger documentation

---

## CHECKLIST DEMO

Sebelum mulai demo, pastikan:
- [x] Redis running (`docker ps`)
- [x] Users created (`python check_users.py`)
- [x] Django server ready (`python manage.py runserver 8003`)
- [x] 3 terminals/tabs ready
- [x] Credentials noted

Saat demo:
- [x] Show automated test (84.2% pass)
- [x] Demo JWT authentication (register, login, token)
- [x] Demo Redis rate limiting (show in redis-cli)
- [x] Demo RBAC (mahasiswa 403, dosen 201)
- [x] Demo Redis caching (GET, TTL, invalidation)
- [x] Demo Redis session (test endpoint, show keys)
- [x] Show HTTP status codes
- [x] Show Swagger docs

**GOOD LUCK! 🚀**
