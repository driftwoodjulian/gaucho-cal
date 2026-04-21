import sqlite3
import sys
import os

try:
    conn = sqlite3.connect('gaucho_cal.db')
    cursor = conn.cursor()
    
    print("Checking users table schema for Trajectory Math Engine updates...")
    cursor.execute("PRAGMA table_info(users)")
    columns = [col[1] for col in cursor.fetchall()]
    
    # Add gender
    if 'gender' not in columns:
        print("Adding gender column...")
        cursor.execute("ALTER TABLE users ADD COLUMN gender TEXT DEFAULT 'male'")
        
    # Add activity factor
    if 'activity_factor' not in columns:
        print("Adding activity_factor column...")
        cursor.execute("ALTER TABLE users ADD COLUMN activity_factor REAL DEFAULT 1.2")
        
    # Add body_fat_percentage
    if 'body_fat_percentage' not in columns:
        print("Adding body_fat_percentage column...")
        cursor.execute("ALTER TABLE users ADD COLUMN body_fat_percentage REAL")
    
    conn.commit()
    conn.close()
    print("Math Engine Schema Migration successful.")
except Exception as e:
    print(f"Migration failed: {e}")
