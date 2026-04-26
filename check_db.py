import sqlite3

conn = sqlite3.connect('local_storage.db')
cursor = conn.cursor()

# List tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print("Tables:", tables)

# Check users
try:
    cursor.execute("SELECT * FROM users")
    rows = cursor.fetchall()
    print(f"\nUsers table ({len(rows)} rows):")
    for r in rows:
        print(f"  {r}")
except Exception as e:
    print(f"Error reading users: {e}")

# Check column info
try:
    cursor.execute("PRAGMA table_info(users)")
    cols = cursor.fetchall()
    print("\nUsers table columns:")
    for c in cols:
        print(f"  {c}")
except Exception as e:
    print(f"Error: {e}")

conn.close()
