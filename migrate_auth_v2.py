import sqlite3
import sys
import os

# Add local path to sys.path to import security
sys.path.append(os.getcwd())
from backend.core.security import get_password_hash

try:
    conn = sqlite3.connect('gaucho_cal.db')
    cursor = conn.cursor()
    
    print("Checking schema...")
    cursor.execute("PRAGMA table_info(users)")
    columns = [col[1] for col in cursor.fetchall()]
    
    if 'username' not in columns:
        print("Adding username column...")
        cursor.execute("ALTER TABLE users ADD COLUMN username TEXT")
    if 'password_hash' not in columns:
        print("Adding password_hash column...")
        cursor.execute("ALTER TABLE users ADD COLUMN password_hash TEXT")
    
    # 2. Fetch existing users
    cursor.execute("SELECT id, name FROM users WHERE username IS NULL")
    users = cursor.fetchall()
    
    if not users:
        print("No users need seeding.")
    else:
        # 3. Seed existing users with default credentials (Username: Name_lower, Password: '123456')
        print(f"Seeding {len(users)} users...")
        default_pw_hash = get_password_hash("123456")
        
        for user_id, name in users:
            base_username = name.lower().replace(" ", "_").strip()
            # Ensure uniqueness
            unique_username = f"{base_username}_{user_id}"
            
            print(f"Updating User {user_id} ({name}) -> Username: {unique_username}")
            cursor.execute(
                "UPDATE users SET username = ?, password_hash = ? WHERE id = ?",
                (unique_username, default_pw_hash, user_id)
            )
    
    conn.commit()
    conn.close()
    print("Migration successful.")
except Exception as e:
    print(f"Migration failed: {e}")
