"""Quick test script to verify the Django app is working."""
import requests
import re
import sys

BASE = 'http://127.0.0.1:8000'

def test_pages():
    """Test that all pages load."""
    pages = ['/index.html', '/Login.html', '/Signup.html']
    for page in pages:
        r = requests.get(BASE + page)
        status = "OK" if r.status_code == 200 else f"FAIL ({r.status_code})"
        print(f"  {page}: {status}")
    return True

def test_signup():
    """Test signup flow."""
    session = requests.Session()
    r = session.get(BASE + '/Signup.html')
    match = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', r.text)
    if not match:
        print("  Could not find CSRF token")
        return False
    csrf = match.group(1)
    data = {
        'csrfmiddlewaretoken': csrf,
        't1': 'testuser',
        't2': 'testpass123',
        't3': '9876543210',
        't4': 'Male',
        't5': 'test@example.com',
        't6': '123 Test Street'
    }
    r = session.post(BASE + '/SignupAction', data=data)
    if r.status_code == 200 and ('successful' in r.text.lower() or 'already exists' in r.text.lower()):
        print("  Signup: OK")
        return True
    else:
        print(f"  Signup: FAIL (status={r.status_code})")
        return False

def test_login():
    """Test login flow."""
    session = requests.Session()
    r = session.get(BASE + '/Login.html')
    match = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', r.text)
    if not match:
        print("  Could not find CSRF token")
        return False
    csrf = match.group(1)
    data = {
        'csrfmiddlewaretoken': csrf,
        't1': 'testuser',
        't2': 'testpass123'
    }
    r = session.post(BASE + '/LoginAction', data=data)
    if r.status_code == 200 and ('welcome' in r.text.lower() or 'successful' in r.text.lower() or 'workspace' in r.text.lower()):
        print("  Login: OK")
        return True
    else:
        print(f"  Login: FAIL (status={r.status_code})")
        # Check if it's a login failed message
        if 'invalid' in r.text.lower() or 'failed' in r.text.lower():
            print("  (Login credentials rejected - user may not exist yet)")
        return False

def test_static():
    """Test that static CSS loads."""
    r = requests.get(BASE + '/static/style.css')
    if r.status_code == 200 and 'Outfit' in r.text:
        print("  Static CSS: OK")
        return True
    else:
        print(f"  Static CSS: FAIL ({r.status_code})")
        return False

if __name__ == '__main__':
    print("\n=== Hybrid IPFS-Ethereum App Tests ===\n")
    
    print("[1] Page Load Tests:")
    test_pages()
    
    print("\n[2] Static Files:")
    test_static()
    
    print("\n[3] Signup Test:")
    test_signup()
    
    print("\n[4] Login Test:")
    test_login()
    
    print("\n=== All tests complete ===\n")
