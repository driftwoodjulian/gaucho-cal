import sqlite3
from backend.core.security import get_password_hash

try:
    conn = sqlite3.connect('gaucho_cal.db')
    cursor = conn.cursor()
    
    # 1. Add username and password_hash columns
    # Using 'TEMP_USER' as a bridge since we can't add UNIQUE constraints on empty columns easily in SQLite logic here
    print("Migrating schema to add username and password_hash...")
    cursor.execute("ALTER TABLE users ADD COLUMN username TEXT")
    cursor.execute("ALTER TABLE users ADD COLUMN password_hash TEXT")
    
    # 2. Fetch existing users
    cursor.execute("SELECT id, name FROM users")
    users = cursor.fetchall()
    
    # 3. Seed existing users with default credentials (Username: Name_lower, Password: '123456')
    default_pw_hash = get_password_hash("123456")
    
    for user_id, name in users:
        base_username = name.lower().replace(" ", "_").strip()
        # Ensure uniqueness in migration check
        unique_username = f"{base_username}_{user_id}"
        
        print(f"Seeding User {user_id} ({name}) -> Username: {unique_username}")
        cursor.execute(
            "UPDATE users SET username = ?, password_hash = ? WHERE id = ?",
            (unique_username, default_pw_hash, user_id)
        )
    
    conn.commit()
    conn.close()
    print("Migration successful. All existing users can now login with password '123456'.")
except Exception as e:
    print(f"Migration failed: {e}")
