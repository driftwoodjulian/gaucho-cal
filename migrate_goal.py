import sqlite3
try:
    conn = sqlite3.connect('gaucho_cal.db')
    conn.execute("ALTER TABLE users ADD COLUMN goal_date TEXT DEFAULT '2026-12-31'")
    conn.commit()
    conn.close()
    print("Migration successful")
except Exception as e:
    print(f"Migration error: {e}")
