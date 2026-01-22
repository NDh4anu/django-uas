#!/usr/bin/env python3
"""
Debug script untuk mengecek masalah login
"""
import os
import django
import sqlite3

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'simple_lms.settings')
django.setup()

from django.contrib.auth import authenticate
from lms.models import User
from django.conf import settings

print("="*60)
print("DEBUG LOGIN ISSUES")
print("="*60)

# 1. Check database file
print("\n[1] Checking Database File")
db_path = settings.DATABASES['default']['NAME']
print(f"Database: {db_path}")
print(f"Exists: {os.path.exists(db_path)}")

# 2. Check SQLite directly
print("\n[2] Raw SQLite Query - Users Table")
try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Check if table exists
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='lms_user';")
    if not cursor.fetchone():
        print("[ERROR] Table lms_user does not exist!")
    else:
        # Get all users
        cursor.execute("""
            SELECT id, username, email, is_active, is_staff, is_superuser, role
            FROM lms_user
        """)
        users = cursor.fetchall()
        
        print(f"Total users in database: {len(users)}")
        print("\nUser Details:")
        print("-" * 80)
        for user in users:
            user_id, username, email, is_active, is_staff, is_superuser, role = user
            print(f"ID: {user_id}")
            print(f"  Username: {username}")
            print(f"  Email: {email or '(empty)'}")
            print(f"  Role: {role}")
            print(f"  is_active: {bool(is_active)}")
            print(f"  is_staff: {bool(is_staff)} {'<-- NEED THIS FOR ADMIN' if not is_staff else '✓ CAN ACCESS ADMIN'}")
            print(f"  is_superuser: {bool(is_superuser)}")
            print()
    
    conn.close()
except Exception as e:
    print(f"[ERROR] SQLite query failed: {e}")

# 3. Check via Django ORM
print("\n[3] Django ORM Query")
try:
    users = User.objects.all()
    print(f"Total users via ORM: {users.count()}")
    
    for user in users:
        print(f"\nUser: {user.username}")
        print(f"  ID: {user.id}")
        print(f"  Role: {user.role}")
        print(f"  is_active: {user.is_active}")
        print(f"  is_staff: {user.is_staff}")
        print(f"  has_usable_password: {user.has_usable_password()}")
        
except Exception as e:
    print(f"[ERROR] Django query failed: {e}")

# 4. Test Authentication
print("\n[4] Testing Django Authentication")
test_users = [
    ('dosen_user', 'dosen123'),
    ('student_user', 'student123'),
    ('admin', 'admin123'),
]

for username, password in test_users:
    try:
        # Check if user exists
        user_obj = User.objects.filter(username=username).first()
        if not user_obj:
            print(f"\n❌ {username}: USER NOT FOUND")
            continue
        
        print(f"\n{username}:")
        print(f"  Exists: ✓")
        print(f"  is_active: {user_obj.is_active}")
        print(f"  Password check: {user_obj.check_password(password)}")
        
        # Test Django authenticate
        auth_user = authenticate(username=username, password=password)
        if auth_user:
            print(f"  Django authenticate: ✓ SUCCESS")
            print(f"  Can login to API: ✓ YES")
            print(f"  Can login to Admin: {'✓ YES' if auth_user.is_staff else '❌ NO (needs is_staff=True)'}")
        else:
            print(f"  Django authenticate: ❌ FAILED")
            print(f"  Reason: Password incorrect or user not active")
            
    except Exception as e:
        print(f"\n❌ {username}: ERROR - {e}")

# 5. Instructions
print("\n" + "="*60)
print("SUMMARY & SOLUTIONS")
print("="*60)

print("\n[A] Admin Panel Login (http://localhost:8003/admin)")
print("    Requirements:")
print("    - is_active = True")
print("    - is_staff = True  <-- MOST IMPORTANT")
print("    - Valid password")

print("\n[B] API Login (http://localhost:8003/api/auth/login)")
print("    Requirements:")
print("    - is_active = True")
print("    - Valid password")
print("    - No need is_staff")

print("\n[C] Fix User Permissions:")
print("    Run this in shell:")
print("    python manage.py shell")
print("    >>> from lms.models import User")
print("    >>> user = User.objects.get(username='dosen_user')")
print("    >>> user.is_staff = True")
print("    >>> user.is_superuser = True")
print("    >>> user.save()")

print("\n[D] Test API Login with curl:")
print("    curl -X POST http://localhost:8003/api/auth/login \\")
print("      -H 'Content-Type: application/json' \\")
print("      -d '{\"username\":\"dosen_user\",\"password\":\"dosen123\"}'")

print("\n" + "="*60)
