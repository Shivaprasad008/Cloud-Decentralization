import sqlite3
import os

# Simulate the readDetails function
LOCAL_DB_PATH = 'local_storage.db'

def readDetails_test(contract_type):
    details = ""
    try:
        conn = sqlite3.connect(LOCAL_DB_PATH)
        cursor = conn.cursor()
        if contract_type == 'signup':
            cursor.execute("SELECT username, password, contact, gender, email, address FROM users")
            rows = cursor.fetchall()
            details = "\n".join([f"{r[0]}#{r[1]}#{r[2]}#{r[3]}#{r[4]}#{r[5]}" for r in rows])
            if details:
                details += "\n"
        conn.close()
        print(f"Details string ({len(details)} chars):")
        print(repr(details))
    except Exception as e:
        print(f"Error: {e}")
        details = ""
    
    # Now simulate login check
    test_username = "shiva11"
    test_password = "147852369"
    
    status = "none"
    if details:
        arr = details.split("\n")
        print(f"\nSplit into {len(arr)} lines:")
        for i, line in enumerate(arr):
            print(f"  Line {i}: {repr(line)}")
            line = line.strip()
            if not line:
                continue
            array = line.split("#")
            print(f"    Parts: {array}")
            if len(array) >= 2 and array[0] == test_username and test_password == array[1]:
                status = "Login successful!"
                print(f"    >>> MATCH FOUND!")
                break
    
    print(f"\nFinal status: {status}")

readDetails_test('signup')
