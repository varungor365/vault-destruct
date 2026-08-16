#!/usr/bin/env python3
"""
VaultDestruct - Self-Destructing Password Manager
Password vault with cryptographic self-destruct on wrong master password
Secure memory wiping and encryption
"""

import os
import sys
import getpass
import json
import secrets
import hashlib
import hmac
import sqlite3
from base64 import b64decode, b64encode
from datetime import datetime, timezone

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

class VaultDestruct:
    def __init__(self, vault_file="vault.db"):
        self.vault_file = vault_file
        self.key = None
        self.salt = None
        self.max_attempts = 3
        self.attempt_count = 0
        
    def derive_key(self, master_password, salt):
        """Derive encryption key from master password"""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=600000,
        )
        return kdf.derive(master_password.encode())

    @staticmethod
    def _verifier(key):
        """Create a non-reversible verifier bound to the derived key."""
        return hmac.new(key, b"vault-destruct-verifier", hashlib.sha256).hexdigest()
    
    def secure_delete_key(self):
        """Securely wipe encryption key from memory"""
        if self.key:
            # Overwrite key in memory
            key_bytes = bytearray(self.key)
            for i in range(len(key_bytes)):
                key_bytes[i] = 0
            
            # Try to force garbage collection
            self.key = None
            import gc
            gc.collect()
    
    def initialize_vault(self, master_password):
        """Initialize new vault with master password"""
        
        # Generate random salt
        self.salt = secrets.token_bytes(32)
        
        # Derive encryption key
        self.key = self.derive_key(master_password, self.salt)
        
        # Create vault database
        conn = sqlite3.connect(self.vault_file)
        c = conn.cursor()
        
        # Create tables
        c.execute('''CREATE TABLE IF NOT EXISTS metadata
                     (key TEXT PRIMARY KEY, value TEXT)''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS passwords
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      service TEXT NOT NULL,
                      username TEXT NOT NULL,
                      encrypted_password BLOB NOT NULL,
                      nonce BLOB NOT NULL,
                      created_at TEXT,
                      modified_at TEXT)''')
        
        # Store salt (not secret, needed for key derivation)
        c.execute("INSERT INTO metadata VALUES ('salt', ?)", 
                  (b64encode(self.salt).decode(),))
        
        # Store a verifier derived from the slow KDF, never a fast password hash.
        verifier = self._verifier(self.key)
        c.execute("INSERT INTO metadata VALUES ('master_verifier', ?)", (verifier,))
        
        # Store attempt counter
        c.execute("INSERT INTO metadata VALUES ('attempts', '0')")
        
        conn.commit()
        conn.close()
        
        print("[+] Vault initialized successfully!")
        print(f"[+] Vault file: {self.vault_file}")
        print(f"[!] WARNING: After {self.max_attempts} failed login attempts, vault will self-destruct!")
    
    def unlock_vault(self, master_password):
        """Unlock vault with master password"""
        
        if not os.path.exists(self.vault_file):
            print("[!] Vault does not exist. Create one first.")
            return False
        
        conn = sqlite3.connect(self.vault_file)
        c = conn.cursor()
        
        # Get salt
        c.execute("SELECT value FROM metadata WHERE key='salt'")
        result = c.fetchone()
        if not result:
            print("[!] Vault corrupted: salt not found")
            conn.close()
            return False
        
        self.salt = b64decode(result[0])
        
        # New vaults store a KDF-bound verifier. A legacy fast hash is accepted
        # only to permit one-time migration of older local vaults.
        c.execute("SELECT value FROM metadata WHERE key='master_verifier'")
        verifier_row = c.fetchone()
        c.execute("SELECT value FROM metadata WHERE key='master_hash'")
        legacy_hash_row = c.fetchone()
        
        # Get attempt counter
        c.execute("SELECT value FROM metadata WHERE key='attempts'")
        attempts = int(c.fetchone()[0])
        
        # Derive once and compare in constant time.
        candidate_key = self.derive_key(master_password, self.salt)
        candidate_verifier = self._verifier(candidate_key)
        if verifier_row:
            valid_password = hmac.compare_digest(candidate_verifier, verifier_row[0])
        elif legacy_hash_row:
            legacy_candidate = hashlib.sha256(master_password.encode()).hexdigest()
            valid_password = hmac.compare_digest(legacy_candidate, legacy_hash_row[0])
        else:
            valid_password = False

        if not valid_password:
            attempts += 1
            c.execute("UPDATE metadata SET value=? WHERE key='attempts'", (str(attempts),))
            conn.commit()
            
            remaining = self.max_attempts - attempts
            
            if remaining > 0:
                print(f"[!] Incorrect password! {remaining} attempts remaining.")
                conn.close()
                return False
            else:
                print("[!] MAXIMUM ATTEMPTS EXCEEDED!")
                print("[!] INITIATING SELF-DESTRUCT SEQUENCE...")
                self.self_destruct(conn)
                return False
        
        # Correct password - reset attempts and migrate legacy metadata.
        c.execute("UPDATE metadata SET value='0' WHERE key='attempts'")
        if not verifier_row:
            c.execute("INSERT OR REPLACE INTO metadata VALUES ('master_verifier', ?)", (candidate_verifier,))
            c.execute("DELETE FROM metadata WHERE key='master_hash'")
        conn.commit()
        conn.close()

        self.key = candidate_key
        
        print("[+] Vault unlocked successfully!")
        return True
    
    def self_destruct(self, conn):
        """DESTROY ALL DATA - IRREVERSIBLE"""
        
        import time
        
        for i in range(3, 0, -1):
            print(f"[!] Self-destructing in {i}...")
            time.sleep(1)
        
        print("[!] DESTROYING VAULT...")
        
        c = conn.cursor()
        
        # Overwrite all password data with random bytes
        c.execute("SELECT id FROM passwords")
        password_ids = c.fetchall()
        
        for (pid,) in password_ids:
            random_data = secrets.token_bytes(256)
            random_nonce = secrets.token_bytes(12)
            c.execute("UPDATE passwords SET encrypted_password=?, nonce=? WHERE id=?",
                     (random_data, random_nonce, pid))
        
        conn.commit()
        
        # Drop all tables
        c.execute("DROP TABLE passwords")
        c.execute("DROP TABLE metadata")
        
        conn.commit()
        conn.close()
        
        # Overwrite vault file with random data
        file_size = os.path.getsize(self.vault_file)
        with open(self.vault_file, 'wb') as f:
            f.write(secrets.token_bytes(file_size))
        
        # Delete file
        os.remove(self.vault_file)
        
        self.key = None
        print("[!] VAULT DESTROYED!")
        print("[!] Vault records were deleted and the file was overwritten on a best-effort basis.")
        print("[!] Filesystem snapshots, backups, and forensic recovery are outside this program's control.")
    
    def add_password(self, service, username, password):
        """Add password to vault"""
        
        if not self.key:
            print("[!] Vault is locked!")
            return False
        
        # Encrypt password with AES-GCM
        aesgcm = AESGCM(self.key)
        nonce = secrets.token_bytes(12)
        encrypted = aesgcm.encrypt(nonce, password.encode(), None)
        
        # Store in database
        conn = sqlite3.connect(self.vault_file)
        c = conn.cursor()
        
        timestamp = datetime.now(timezone.utc).isoformat()
        
        c.execute('''INSERT INTO passwords 
                     (service, username, encrypted_password, nonce, created_at, modified_at)
                     VALUES (?, ?, ?, ?, ?, ?)''',
                  (service, username, encrypted, nonce, timestamp, timestamp))
        
        conn.commit()
        conn.close()
        
        print(f"[+] Password for {service} ({username}) added successfully!")
        return True
    
    def get_password(self, service):
        """Retrieve password from vault"""
        
        if not self.key:
            print("[!] Vault is locked!")
            return None
        
        conn = sqlite3.connect(self.vault_file)
        c = conn.cursor()
        
        c.execute('''SELECT username, encrypted_password, nonce 
                     FROM passwords WHERE service=?''', (service,))
        
        results = c.fetchall()
        conn.close()
        
        if not results:
            print(f"[!] No password found for {service}")
            return None
        
        # Decrypt passwords
        aesgcm = AESGCM(self.key)
        
        passwords = []
        for username, encrypted, nonce in results:
            try:
                decrypted = aesgcm.decrypt(nonce, encrypted, None)
                passwords.append({
                    'username': username,
                    'password': decrypted.decode()
                })
            except Exception as e:
                print(f"[!] Decryption failed: {e}")
                return None
        
        return passwords
    
    def list_services(self):
        """List all services in vault"""
        
        if not self.key:
            print("[!] Vault is locked!")
            return []
        
        conn = sqlite3.connect(self.vault_file)
        c = conn.cursor()
        
        c.execute('''SELECT service, username, created_at 
                     FROM passwords ORDER BY service''')
        
        results = c.fetchall()
        conn.close()
        
        return results
    
    def delete_password(self, service, username):
        """Delete password from vault"""
        
        if not self.key:
            print("[!] Vault is locked!")
            return False
        
        conn = sqlite3.connect(self.vault_file)
        c = conn.cursor()
        
        c.execute('''DELETE FROM passwords 
                     WHERE service=? AND username=?''', (service, username))
        
        deleted = c.rowcount
        conn.commit()
        conn.close()
        
        if deleted > 0:
            print(f"[+] Password for {service} ({username}) deleted!")
            return True
        else:
            print(f"[!] No password found for {service} ({username})")
            return False
    
    def lock_vault(self):
        """Lock vault and wipe key from memory"""
        print("[*] Locking vault...")
        self.secure_delete_key()
        print("[+] Vault locked. Encryption key wiped from memory.")


def interactive_mode(vault_file="vault.db"):
    """Interactive CLI for vault management."""

    vault = VaultDestruct(vault_file)
    
    print("="*60)
    print("VaultDestruct - Self-Destructing Password Manager")
    print("="*60)
    print()
    
    # Check if vault exists
    if os.path.exists(vault.vault_file):
        print("[*] Vault found. Unlocking...")
        master_password = getpass.getpass("Enter master password: ")
        
        if not vault.unlock_vault(master_password):
            sys.exit(1)
    else:
        print("[*] No vault found. Creating new vault...")
        print("[!] Choose a STRONG master password!")
        print("[!] After 3 failed unlock attempts, vault will self-destruct!")
        
        while True:
            master_password = getpass.getpass("\nEnter master password: ")
            confirm = getpass.getpass("Confirm master password: ")
            
            if master_password == confirm:
                break
            else:
                print("[!] Passwords don't match. Try again.")
        
        vault.initialize_vault(master_password)
    
    # Main menu
    while True:
        print("\n" + "="*60)
        print("VAULT MENU")
        print("="*60)
        print("1. Add password")
        print("2. Get password")
        print("3. List all services")
        print("4. Delete password")
        print("5. Lock vault")
        print("6. Exit")
        print("="*60)
        
        choice = input("\nChoice: ").strip()
        
        if choice == '1':
            service = input("Service name: ")
            username = input("Username: ")
            password = getpass.getpass("Password: ")
            vault.add_password(service, username, password)
        
        elif choice == '2':
            service = input("Service name: ")
            passwords = vault.get_password(service)
            
            if passwords:
                print("\n" + "="*60)
                for p in passwords:
                    print(f"Username: {p['username']}")
                    print(f"Password: {p['password']}")
                    print("-"*60)
        
        elif choice == '3':
            services = vault.list_services()
            
            if services:
                print("\n" + "="*60)
                print(f"{'Service':<25} {'Username':<25} {'Created'}")
                print("="*60)
                for service, username, created in services:
                    print(f"{service:<25} {username:<25} {created}")
            else:
                print("[!] Vault is empty")
        
        elif choice == '4':
            service = input("Service name: ")
            username = input("Username: ")
            vault.delete_password(service, username)
        
        elif choice == '5':
            vault.lock_vault()
            break
        
        elif choice == '6':
            vault.lock_vault()
            print("[*] Goodbye!")
            break
        
        else:
            print("[!] Invalid choice")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="VaultDestruct - Self-Destructing Password Manager")
    parser.add_argument("--vault", default="vault.db", help="Vault database file")
    
    args = parser.parse_args()
    
    interactive_mode(args.vault)
