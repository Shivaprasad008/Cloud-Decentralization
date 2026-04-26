from django.shortcuts import render
from django.template import RequestContext
from django.contrib import messages
from django.http import HttpResponse
import datetime
import os
import json
from django.core.files.storage import FileSystemStorage
import pickle
from hashlib import sha256
import requests as http_requests
import sqlite3
import traceback

# ============================================================
# Configuration
# ============================================================
BLOCKCHAIN_ADDRESS = 'http://127.0.0.1:9545'
IPFS_HOST = 'http://127.0.0.1'
IPFS_PORT = 5001
DEPLOYED_CONTRACT_ADDRESS = '0xD3aE10D2910eD0bA40B9d192ceaB4fbd75E02779'
SMART_CONTRACT_PATH = 'SmartContract.json'

# Base directory for the project
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Local fallback database
LOCAL_DB_PATH = os.path.join(BASE_DIR, 'local_storage.db')
LOCAL_FILES_DIR = os.path.join(BASE_DIR, 'CloudApp', 'static', 'files')

# ============================================================
# ECC Encryption (with fallback if ecies not installed)
# ============================================================
try:
    from ecies.utils import generate_eth_key, generate_key
    from ecies import encrypt as ecc_encrypt_func, decrypt as ecc_decrypt_func
    ECC_AVAILABLE = True
except ImportError:
    ECC_AVAILABLE = False
    print("[WARNING] ecies not available. Encryption will be skipped.")

# ============================================================
# Web3/Blockchain (with fallback)
# ============================================================
try:
    from web3 import Web3, HTTPProvider
    WEB3_AVAILABLE = True
except ImportError:
    WEB3_AVAILABLE = False
    print("[WARNING] web3 not available. Using local storage fallback.")

# ============================================================
# Global state
# ============================================================
details = ""
username = ""
dec_time = ""
contract = None

# ============================================================
# Local SQLite Fallback Database
# ============================================================
def init_local_db():
    """Initialize local SQLite database for fallback storage."""
    conn = sqlite3.connect(LOCAL_DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            contact TEXT,
            gender TEXT,
            email TEXT,
            address TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner TEXT NOT NULL,
            file_hash TEXT NOT NULL,
            upload_time TEXT NOT NULL,
            filename TEXT NOT NULL,
            storage_type TEXT DEFAULT 'local'
        )
    ''')
    conn.commit()
    conn.close()

# Initialize database on module load
init_local_db()

# ============================================================
# Service Availability Checks
# ============================================================
def is_blockchain_available():
    """Check if Ganache/blockchain is running."""
    if not WEB3_AVAILABLE:
        return False
    try:
        web3 = Web3(HTTPProvider(BLOCKCHAIN_ADDRESS))
        return web3.is_connected()
    except Exception:
        return False

def is_ipfs_available():
    """Check if IPFS daemon is running."""
    try:
        resp = http_requests.post(
            f'{IPFS_HOST}:{IPFS_PORT}/api/v0/id',
            timeout=3
        )
        return resp.status_code == 200
    except Exception:
        return False

# ============================================================
# Simple IPFS API wrapper
# ============================================================
class SimpleIPFS:
    def __init__(self, host=IPFS_HOST, port=IPFS_PORT):
        self.base_url = f'{host}:{port}/api/v0'

    def add_pyobj(self, data):
        """Add a Python object (bytes) to IPFS and return the hash"""
        files = {'file': ('data', pickle.dumps(data))}
        resp = http_requests.post(f'{self.base_url}/add', files=files, timeout=30)
        return resp.json()['Hash']

    def get_pyobj(self, hash_code):
        """Get a Python object from IPFS by hash"""
        resp = http_requests.post(f'{self.base_url}/cat', params={'arg': hash_code}, timeout=30)
        return pickle.loads(resp.content)

def get_api():
    return SimpleIPFS()

# ============================================================
# ECC Key Management
# ============================================================
def ECCGenerateKeys():
    """Generate or load ECC public and private keys."""
    if not ECC_AVAILABLE:
        return None, None

    pvt_key_path = os.path.join(BASE_DIR, "pvt.key")
    pri_key_path = os.path.join(BASE_DIR, "pri.key")

    if os.path.exists(pvt_key_path):
        with open(pvt_key_path, 'rb') as f:
            private_key = f.read().decode()
        with open(pri_key_path, 'rb') as f:
            public_key = f.read().decode()
    else:
        secret_key = generate_eth_key()
        private_key = secret_key.to_hex()
        public_key = secret_key.public_key.to_hex()
        with open(pvt_key_path, 'wb') as f:
            f.write(private_key.encode())
        with open(pri_key_path, 'wb') as f:
            f.write(public_key.encode())
    return private_key, public_key

def ECCEncrypt(plainText, public_key):
    """ECC encryption with fallback to passthrough."""
    if not ECC_AVAILABLE or public_key is None:
        return plainText  # passthrough if no encryption available
    return ecc_encrypt_func(public_key, plainText)

def ECCDecrypt(encrypted_data, private_key):
    """ECC decryption with fallback to passthrough."""
    if not ECC_AVAILABLE or private_key is None:
        return encrypted_data
    return ecc_decrypt_func(private_key, encrypted_data)

# ============================================================
# Blockchain Operations (with local fallback)
# ============================================================
def readDetails(contract_type):
    """Read data from blockchain AND local DB, merging results.
    
    This ensures that even if blockchain was restarted/redeployed and has
    empty data, users stored in the local SQLite DB can still log in.
    """
    global details
    details = ""

    blockchain_details = ""
    local_details = ""

    # 1. Try reading from blockchain
    if is_blockchain_available():
        try:
            web3 = Web3(HTTPProvider(BLOCKCHAIN_ADDRESS))
            web3.eth.default_account = web3.eth.accounts[0]
            with open(SMART_CONTRACT_PATH) as file:
                contract_json = json.load(file)
                contract_abi = contract_json['abi']
            bc_contract = web3.eth.contract(
                address=DEPLOYED_CONTRACT_ADDRESS, abi=contract_abi
            )
            if contract_type == 'signup':
                blockchain_details = bc_contract.functions.getSignup().call()
            elif contract_type == 'userdata':
                blockchain_details = bc_contract.functions.getData().call()
            print(f"[BLOCKCHAIN] Read {contract_type}: {len(blockchain_details)} chars")
        except Exception as e:
            print(f"[BLOCKCHAIN ERROR] {e}, will use local DB")

    # 2. Always read from local SQLite as well
    try:
        conn = sqlite3.connect(LOCAL_DB_PATH)
        cursor = conn.cursor()
        if contract_type == 'signup':
            cursor.execute("SELECT username, password, contact, gender, email, address FROM users")
            rows = cursor.fetchall()
            local_details = "\n".join([f"{r[0]}#{r[1]}#{r[2]}#{r[3]}#{r[4]}#{r[5]}" for r in rows])
            if local_details:
                local_details += "\n"
        elif contract_type == 'userdata':
            cursor.execute("SELECT owner, file_hash, upload_time, filename FROM files")
            rows = cursor.fetchall()
            local_details = "\n".join([f"{r[0]}#{r[1]}#{r[2]}#{r[3]}" for r in rows])
            if local_details:
                local_details += "\n"
        conn.close()
        print(f"[LOCAL DB] Read {contract_type}: {len(local_details)} chars")
    except Exception as e:
        print(f"[LOCAL DB ERROR] {e}")

    # 3. Merge: combine unique entries from both sources
    seen_keys = set()
    merged_lines = []

    for source in [blockchain_details, local_details]:
        if not source:
            continue
        for line in source.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
            parts = line.split("#")
            # Use the first field (username or owner) as key to deduplicate
            key = parts[0] if parts else line
            if contract_type == 'userdata':
                # For files, use owner+hash+filename as key (allow same user multiple files)
                key = f"{parts[0]}_{parts[1]}_{parts[3]}" if len(parts) >= 4 else line
            if key not in seen_keys:
                seen_keys.add(key)
                merged_lines.append(line)

    if merged_lines:
        details = "\n".join(merged_lines) + "\n"
    else:
        details = ""

    print(f"[MERGED] {contract_type}: {len(merged_lines)} unique entries, {len(details)} chars")

def saveDataBlockChain(currentData, contract_type):
    """Save data to blockchain, fall back to local DB."""
    global details, contract

    blockchain_saved = False

    if is_blockchain_available():
        try:
            web3 = Web3(HTTPProvider(BLOCKCHAIN_ADDRESS))
            web3.eth.default_account = web3.eth.accounts[0]
            with open(SMART_CONTRACT_PATH) as file:
                contract_json = json.load(file)
                contract_abi = contract_json['abi']
            bc_contract = web3.eth.contract(
                address=DEPLOYED_CONTRACT_ADDRESS, abi=contract_abi
            )
            readDetails(contract_type)
            if contract_type == 'signup':
                details += currentData
                msg = bc_contract.functions.setSignup(details).transact()
                web3.eth.wait_for_transaction_receipt(msg)
            elif contract_type == 'userdata':
                details += currentData
                msg = bc_contract.functions.setData(details).transact()
                web3.eth.wait_for_transaction_receipt(msg)
            blockchain_saved = True
            print(f"[BLOCKCHAIN] Saved {contract_type} successfully")
        except Exception as e:
            print(f"[BLOCKCHAIN ERROR] {e}, falling back to local DB")

    # Always save to local DB (as backup or primary)
    try:
        conn = sqlite3.connect(LOCAL_DB_PATH)
        cursor = conn.cursor()
        parts = currentData.strip().split("#")
        if contract_type == 'signup' and len(parts) >= 6:
            cursor.execute(
                "INSERT OR IGNORE INTO users (username, password, contact, gender, email, address) VALUES (?, ?, ?, ?, ?, ?)",
                (parts[0], parts[1], parts[2], parts[3], parts[4], parts[5])
            )
        elif contract_type == 'userdata' and len(parts) >= 4:
            cursor.execute(
                "INSERT INTO files (owner, file_hash, upload_time, filename, storage_type) VALUES (?, ?, ?, ?, ?)",
                (parts[0], parts[1], parts[2], parts[3],
                 'blockchain+local' if blockchain_saved else 'local')
            )
        conn.commit()
        conn.close()
        print(f"[LOCAL DB] Saved {contract_type} successfully")
    except Exception as e:
        print(f"[LOCAL DB ERROR] {e}")


# ============================================================
# View Functions
# ============================================================

def index(request):
    if request.method == 'GET':
        return render(request, 'index.html', {})


def Login(request):
    if request.method == 'GET':
        return render(request, 'Login.html', {})


def Signup(request):
    if request.method == 'GET':
        return render(request, 'Signup.html', {})


def UploadFile(request):
    if request.method == 'GET':
        return render(request, 'UploadFile.html', {})


def DownloadFileDataRequest(request):
    if request.method == 'GET':
        global dec_time
        hashcode = request.GET.get('hash', False)
        filename_param = request.GET.get('file', False)

        if not hashcode or not filename_param:
            return HttpResponse("Missing parameters", status=400)

        try:
            # Try IPFS first
            if is_ipfs_available():
                content = get_api().get_pyobj(hashcode)
                private_key, public_key = ECCGenerateKeys()
                decrypted = ECCDecrypt(content, private_key)
            else:
                # Fallback: read from local file storage
                local_path = os.path.join(LOCAL_FILES_DIR, filename_param)
                if os.path.exists(local_path):
                    with open(local_path, 'rb') as f:
                        encrypted_content = f.read()
                    private_key, public_key = ECCGenerateKeys()
                    decrypted = ECCDecrypt(encrypted_content, private_key)
                else:
                    return HttpResponse(
                        "File not found. IPFS is offline and file not available locally.",
                        status=404
                    )

            response = HttpResponse(decrypted, content_type='application/force-download')
            response['Content-Disposition'] = f'attachment; filename={filename_param}'
            return response
        except Exception as e:
            print(f"[DOWNLOAD ERROR] {e}")
            traceback.print_exc()
            return HttpResponse(f"Error downloading file: {str(e)}", status=500)


def DownloadFile(request):
    if request.method == 'GET':
        global username
        strdata = '<table border=1 align=center width=100%><tr>'
        strdata += '<th><font size="" color="black">Data Owner</font></th>'
        strdata += '<th><font size="" color="black">File Address / Hash</font></th>'
        strdata += '<th><font size="" color="black">Upload Date Time</font></th>'
        strdata += '<th><font size="" color="black">Filename</font></th>'
        strdata += '<th><font size="" color="black">Download File</font></th></tr>'

        try:
            readDetails('userdata')
            if details:
                arr = details.split("\n")
                found = False
                for i in range(len(arr)):
                    line = arr[i].strip()
                    if not line:
                        continue
                    array = line.split("#")
                    if len(array) >= 4 and array[0] == username:
                        found = True
                        strdata += f'<tr><td><font size="" color="black">{array[0]}</font></td>'
                        strdata += f'<td><font size="" color="black">{array[1]}</font></td>'
                        strdata += f'<td><font size="" color="black">{array[2]}</font></td>'
                        strdata += f'<td><font size="" color="black">{array[3]}</font></td>'
                        strdata += f'<td><a href="DownloadFileDataRequest?hash={array[1]}&file={array[3]}"><font size=3 color=black>Download File</font></a></td></tr>'
                if not found:
                    strdata += '<tr><td colspan="5" style="text-align:center; padding:20px;">No files uploaded yet. Go to Upload File to get started.</td></tr>'
            else:
                strdata += '<tr><td colspan="5" style="text-align:center; padding:20px;">No files found. Upload your first file!</td></tr>'
        except Exception as e:
            print(f"[DOWNLOAD LIST ERROR] {e}")
            traceback.print_exc()
            strdata += f'<tr><td colspan="5" style="text-align:center; padding:20px; color:red;">Error loading files: {str(e)}</td></tr>'

        strdata += '</table>'
        context = {'data': strdata}
        return render(request, 'ViewSharedMessages.html', context)


def LoginAction(request):
    if request.method == 'POST':
        global username
        username = request.POST.get('t1', False)
        password = request.POST.get('t2', False)

        if not username or not password:
            context = {'data': 'Please enter both username and password'}
            return render(request, 'Login.html', context)

        # Sanitize: '#' in input would break the delimited storage format
        username = username.strip()
        password = password.strip()

        try:
            # Method 1: Try merged blockchain + local DB lookup
            readDetails('signup')
            status = "none"

            if details:
                arr = details.split("\n")
                for i in range(len(arr)):
                    line = arr[i].strip()
                    if not line:
                        continue
                    array = line.split("#")
                    if len(array) >= 2 and array[0] == username and password == array[1]:
                        status = "Login successful! Your identity is verified."
                        break

            # Method 2: Direct SQLite lookup as safety net
            if status == "none":
                try:
                    conn = sqlite3.connect(LOCAL_DB_PATH)
                    cursor = conn.cursor()
                    cursor.execute(
                        "SELECT username FROM users WHERE username = ? AND password = ?",
                        (username, password)
                    )
                    row = cursor.fetchone()
                    conn.close()
                    if row:
                        status = "Login successful! Your identity is verified."
                        print(f"[LOGIN] User '{username}' authenticated via direct DB lookup")
                except Exception as db_err:
                    print(f"[LOGIN DB FALLBACK ERROR] {db_err}")

            if status != 'none':
                context = {'data': str(status)}
                return render(request, 'UserScreen.html', context)
            else:
                context = {'data': 'Invalid username or password. Please try again.'}
                return render(request, 'Login.html', context)

        except Exception as e:
            print(f"[LOGIN ERROR] {e}")
            traceback.print_exc()
            context = {'data': f'Login error: {str(e)}. Please ensure services are running.'}
            return render(request, 'Login.html', context)


def UploadFileAction(request):
    if request.method == 'POST':
        global username

        if not username:
            context = {'data': 'Please login first before uploading files.'}
            return render(request, 'UploadFile.html', context)

        try:
            filename = request.FILES['t1'].name
            myfile = request.FILES['t1'].read()

            # Encrypt the file
            private_key, public_key = ECCGenerateKeys()
            ecc_encrypted = ECCEncrypt(myfile, public_key)

            now = datetime.datetime.now()
            current_time = now.strftime("%Y-%m-%d %H:%M:%S")

            # Try to upload to IPFS
            hashcode = None
            if is_ipfs_available():
                try:
                    hashcode = get_api().add_pyobj(ecc_encrypted)
                    print(f"[IPFS] File uploaded with hash: {hashcode}")
                except Exception as e:
                    print(f"[IPFS ERROR] {e}")

            # Always save locally as backup
            if not os.path.exists(LOCAL_FILES_DIR):
                os.makedirs(LOCAL_FILES_DIR)
            local_file_path = os.path.join(LOCAL_FILES_DIR, filename)
            with open(local_file_path, "wb") as file:
                file.write(ecc_encrypted if isinstance(ecc_encrypted, bytes) else myfile)

            # If IPFS failed, generate a local hash
            if not hashcode:
                hashcode = sha256(ecc_encrypted if isinstance(ecc_encrypted, bytes) else myfile).hexdigest()[:46]
                hashcode = "LOCAL_" + hashcode

            # Save metadata to blockchain/local DB
            data = f"{username}#{hashcode}#{current_time}#{filename}\n"
            saveDataBlockChain(data, "userdata")

            storage_mode = "IPFS + Blockchain" if is_ipfs_available() and is_blockchain_available() else "Local Storage"
            output = f'''
            <div style="text-align:center;">
                <div style="font-size:2rem; margin-bottom:10px;">✅</div>
                <strong>File uploaded successfully!</strong><br/><br/>
                <strong>Filename:</strong> {filename}<br/>
                <strong>Hash:</strong> <code>{hashcode}</code><br/>
                <strong>Storage:</strong> {storage_mode}<br/>
                <strong>Time:</strong> {current_time}
            </div>
            '''
            context = {'data': output}
            return render(request, 'UploadFile.html', context)

        except Exception as e:
            print(f"[UPLOAD ERROR] {e}")
            traceback.print_exc()
            context = {'data': f'Upload failed: {str(e)}'}
            return render(request, 'UploadFile.html', context)


def SignupAction(request):
    if request.method == 'POST':
        global details
        signup_username = request.POST.get('t1', False)
        password = request.POST.get('t2', False)
        contact = request.POST.get('t3', False)
        gender = request.POST.get('t4', False)
        email = request.POST.get('t5', False)
        address = request.POST.get('t6', False)

        if not signup_username or not password:
            context = {"data": "Username and password are required."}
            return render(request, 'Signup.html', context)

        # Sanitize inputs: '#' would break the delimited storage format
        signup_username = signup_username.strip().replace('#', '')
        password = password.strip().replace('#', '')
        contact = (contact or '').strip().replace('#', '')
        gender = (gender or '').strip().replace('#', '')
        email = (email or '').strip().replace('#', '')
        address = (address or '').strip().replace('#', '')

        if not signup_username or not password:
            context = {"data": "Username and password cannot be empty or contain only '#' characters."}
            return render(request, 'Signup.html', context)

        try:
            # Method 1: Check via merged blockchain + local data
            readDetails('signup')
            status = "none"

            if details:
                arr = details.split("\n")
                for i in range(len(arr)):
                    line = arr[i].strip()
                    if not line:
                        continue
                    array = line.split("#")
                    if len(array) >= 1 and array[0] == signup_username:
                        status = f"{signup_username} already exists"
                        break

            # Method 2: Direct DB duplicate check as safety net
            if status == "none":
                try:
                    conn = sqlite3.connect(LOCAL_DB_PATH)
                    cursor = conn.cursor()
                    cursor.execute("SELECT username FROM users WHERE username = ?", (signup_username,))
                    row = cursor.fetchone()
                    conn.close()
                    if row:
                        status = f"{signup_username} already exists"
                        print(f"[SIGNUP] Duplicate detected via direct DB lookup")
                except Exception as db_err:
                    print(f"[SIGNUP DB CHECK ERROR] {db_err}")

            if status == "none":
                data = f"{signup_username}#{password}#{contact}#{gender}#{email}#{address}\n"
                saveDataBlockChain(data, "signup")

                storage_mode = "Blockchain" if is_blockchain_available() else "Local Database"
                context = {"data": f"✅ Registration successful! Your account has been saved to {storage_mode}. You can now login."}
                return render(request, 'Signup.html', context)
            else:
                context = {"data": f"⚠️ {status}. Please choose a different username."}
                return render(request, 'Signup.html', context)

        except Exception as e:
            print(f"[SIGNUP ERROR] {e}")
            traceback.print_exc()
            context = {"data": f"Registration error: {str(e)}"}
            return render(request, 'Signup.html', context)
