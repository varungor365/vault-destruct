# VaultDestruct - Self-Destructing Password Manager

[![Python](https://img.shields.io/badge/Python-3.8+-blue?style=flat&logo=python)](https://www.python.org/)
[![Crypto](https://img.shields.io/badge/Encryption-AES--256-red?style=flat&logo=letsencrypt)](https://cryptography.io/)
[![License](https://img.shields.io/badge/License-GPL--3.0-green)](LICENSE)

Secure password vault with military-grade encryption and unique self-destruct mechanism after failed login attempts.

## 🎯 Features

- **AES-256 Encryption** - Military-grade security
- **PBKDF2 Key Derivation** - 100,000 iterations
- **Self-Destruct Mechanism** - Auto-wipes after 3 failed attempts
- **Secure Password Generation** - Cryptographically random passwords
- **Anti-Forensics** - Secure data deletion
- **Master Password Protection** - Single key for all passwords
- **Cross-Platform** - Works on Windows, Linux, macOS

---

## 🚀 Quick Start

### Installation

```bash
git clone https://github.com/varungor365/vault-destruct.git
cd vault-destruct
pip install -r requirements.txt
```

### Interactive Mode

```bash
python vault_destruct.py
```

Follow the prompts to:
1. Create master password
2. Store passwords
3. Retrieve passwords
4. Generate secure passwords

---

## 📊 Expected Output

```
[+] VaultDestruct v1.0 - Self-Destructing Password Manager
[+] Vault file not found. Creating new vault...

[?] Create master password: ********
[+] Master password set!

[+] Vault created: vault.encrypted
[!] WARNING: 3 failed login attempts = PERMANENT DATA LOSS

Main Menu:
1. Store password
2. Retrieve password
3. Generate password
4. List accounts
5. Exit

[>] Choice: 1
[>] Service name: github.com
[>] Username: varungor365
[>] Password (or 'generate'): generate

[+] Generated secure password: #K9$mP2@vL8&qR5!
[+] Password stored successfully!

[+] Encryption details:
    Algorithm: AES-256-GCM
    Key derivation: PBKDF2-SHA256
    Iterations: 100,000
    Salt: 32 bytes (random)
```

---

## ⚠️ CRITICAL WARNING

**SELF-DESTRUCT FEATURE:**

After **3 consecutive failed master password attempts**, the vault **PERMANENTLY DESTROYS ALL DATA**.

This is intentional for maximum security, but means:
- ❌ No recovery possible
- ❌ No backup unless you create one
- ❌ Forgotten password = lost data

**Recommendation:** Write down your master password in a secure physical location.

---

## 🔐 Security Features

### Encryption:
- **AES-256-GCM** - Authenticated encryption
- **Random IV** - Unique initialization vector per entry
- **Salt** - Random 32-byte salt for key derivation
- **PBKDF2** - 100,000 iterations prevents brute force

### Anti-Forensics:
- **Secure Deletion** - Overwrites data before deletion
- **Memory Clearing** - Secrets cleared from RAM
- **No Plaintext Storage** - All data encrypted at rest

### Password Generation:
- **Cryptographically Secure** - Uses `secrets` module
- **High Entropy** - Uppercase, lowercase, numbers, symbols
- **Customizable Length** - 12-64 characters

---

## 💻 Usage Examples

### Create Vault
```bash
python vault_destruct.py
# Follow prompts to set master password
```

### Store Password
```
[>] Choice: 1
[>] Service: github.com
[>] Username: user@example.com
[>] Password: generate
```

### Retrieve Password
```
[>] Choice: 2
[>] Service: github.com

[+] Service: github.com
    Username: user@example.com
    Password: #K9$mP2@vL8&qR5!
    Created: 2026-01-07 12:25:00
```

### Generate Password Only
```
[>] Choice: 3
[>] Length (12-64): 24

[+] Generated password: #K9$mP2@vL8&qR5!nB3%zA7^
```

---

## 🔧 Requirements

- Python 3.8+
- cryptography

---

## 🛡️ Threat Model

### Protected Against:
- ✅ Brute force attacks (PBKDF2 + self-destruct)
- ✅ Data extraction (AES-256 encryption)
- ✅ Forensic analysis (secure deletion)
- ✅ Weak passwords (strong generation)

### NOT Protected Against:
- ❌ Keyloggers (capture master password)
- ❌ Memory dumps while unlocked
- ❌ Physical coercion
- ❌ Quantum computing (future threat)

---

## 📚 Technical Details

### File Format:
```
vault.encrypted
├── Salt (32 bytes)
├── Encrypted data (AES-256-GCM)
│   ├── Service name
│   ├── Username
│   ├── Password
│   └── Timestamp
└── Authentication tag (16 bytes)
```

### Key Derivation:
```python
key = PBKDF2(
    password=master_password,
    salt=random_32_bytes,
    iterations=100000,
    hash_algorithm=SHA256
)
```

---

## 🤝 Contributing

Security improvements welcome! Please report vulnerabilities responsibly.

---

## 📜 License

GPL-3.0 - See [LICENSE](LICENSE)

---

## ⚠️ Disclaimer

This tool provides strong encryption but no software is 100% secure. 

**Recommendations:**
- Use strong master password (16+ characters)
- Enable 2FA on important accounts
- Keep offline backup (encrypted USB)
- Don't forget your master password!

---

## 👨‍💻 Author

**Varun Goradhiya**
- GitHub: [@varungor365](https://github.com/varungor365)

---

**Related Projects:**
- [sqli-blocker-waf](https://github.com/varungor365/sqli-blocker-waf) - Web security
- [shadowc2](https://github.com/varungor365/shadowc2) - Steganography

---

*Secure password management with self-destruct protection.* 🔐💥


## Status and limitations

This is a local research and portfolio project, not a replacement for a professionally reviewed password manager. It uses authenticated encryption for vault entries and a password-derived key verifier; it does not eliminate risks from compromised hosts, memory capture, filesystem snapshots, backups, or malware.

The self-destruct path is a best-effort application-level deletion routine. Filesystem journaling, snapshots, cloud backups, and forensic recovery are outside the program’s control. Keep an independent, encrypted backup if the stored data matters.

The command-line `--vault` option selects the vault database path. Use a path with permissions restricted to the current user, and never place a vault in a shared or synchronized directory without understanding the risks.
