import sqlite3

def migrate():
    conn = sqlite3.connect('gaucho_cal.db')
    try:
        conn.execute("ALTER TABLE users ADD COLUMN gender TEXT DEFAULT 'male'")
        conn.commit()
        print("Successfully added 'gender' column to users table.")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("Column 'gender' already exists.")
        else:
            print(f"Error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    migrate()
