"""
ssh_crypto_toolkit.py  —  paramiko-quantum-saga

DEMO FIXTURE. Intentionally weak and quantum-vulnerable cryptography, written
to exercise the Enqrypta code scanner. This is NOT real infrastructure, and
NOTHING below is a real credential: every key, password and token is a
synthetic placeholder. Do not deploy. For scanner demonstrations only.

Coverage (what the scanner should light up on):
  - Quantum-vulnerable asymmetric: RSA, ECDSA, DSA, finite-field DH, ECDH  (not CNSA 2.0)
  - Broken hashes: MD5, SHA-1
  - Broken / weak symmetric: DES, 3DES, RC4, AES-ECB
  - Weak SSH transport: SHA-1 KEX, 3DES/arcfour ciphers, HMAC-MD5/SHA-1, no host-key check
  - Legacy TLS 1.0 with export-grade suites and disabled cert validation
  - Hardcoded secrets + embedded private key material
"""

import io
import ssl
import socket
import hashlib

import paramiko
from Crypto.Cipher import DES, DES3, ARC4, AES
from Crypto.PublicKey import RSA, DSA
from cryptography.hazmat.primitives.asymmetric import rsa, ec, dh

# --------------------------------------------------------------------------
# Hardcoded secrets (SYNTHETIC PLACEHOLDERS — not real credentials)
# --------------------------------------------------------------------------
API_KEY = "DEMO-sk-live-000000000000000000000000000000"   # placeholder
DB_PASSWORD = "demo-P@ssw0rd-not-real"                     # placeholder
HMAC_SECRET = b"demo-static-hmac-key-do-not-use"           # placeholder

# Synthetic placeholder private key (NOT a real key)
DEMO_RSA_PRIVATE_KEY = """-----BEGIN RSA PRIVATE KEY-----
DEMOPLACEHOLDERKEYMATERIAL0000000000000000000000000000000000000000
DEMOPLACEHOLDERKEYMATERIAL1111111111111111111111111111111111111111
-----END RSA PRIVATE KEY-----"""


# --------------------------------------------------------------------------
# Broken / weak hashing
# --------------------------------------------------------------------------
def fingerprint(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()            # broken: MD5


def legacy_checksum(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest()           # broken: SHA-1


# --------------------------------------------------------------------------
# Broken / weak symmetric ciphers
# --------------------------------------------------------------------------
def des_encrypt(key: bytes, data: bytes) -> bytes:
    return DES.new(key, DES.MODE_ECB).encrypt(data)        # broken: DES + ECB


def tripledes_encrypt(key: bytes, data: bytes) -> bytes:
    return DES3.new(key, DES3.MODE_CBC, b"12345678").encrypt(data)  # weak: 3DES


def rc4_encrypt(key: bytes, data: bytes) -> bytes:
    return ARC4.new(key).encrypt(data)             # broken: RC4


def aes_ecb_encrypt(key: bytes, data: bytes) -> bytes:
    return AES.new(key, AES.MODE_ECB).encrypt(data)        # weak mode: AES-ECB


# --------------------------------------------------------------------------
# Quantum-vulnerable asymmetric key generation (none are CNSA 2.0 compliant)
# --------------------------------------------------------------------------
def weak_rsa():
    # RSA-1024: below policy AND quantum-vulnerable
    return rsa.generate_private_key(public_exponent=65537, key_size=1024)


def classical_rsa():
    # RSA-2048: quantum-vulnerable asymmetric
    return RSA.generate(2048)


def classical_ecdsa():
    # ECDSA P-256: quantum-vulnerable signature
    return ec.generate_private_key(ec.SECP256R1())


def classical_dsa():
    # DSA: deprecated + quantum-vulnerable
    return DSA.generate(2048)


def classical_dh():
    # Finite-field Diffie-Hellman: quantum-vulnerable key exchange
    return dh.generate_parameters(generator=2, key_size=2048)


def classical_ecdh():
    # ECDH on P-256: classical-only key exchange, quantum-vulnerable (HNDL risk)
    return ec.generate_private_key(ec.SECP256R1())


# --------------------------------------------------------------------------
# Paramiko SSH with weak / quantum-vulnerable transport algorithms
# --------------------------------------------------------------------------
def connect_ssh(host: str, username: str) -> paramiko.SSHClient:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())   # no host-key verification
    client.connect(host, username=username, password=DB_PASSWORD)

    transport = client.get_transport()
    opts = transport.get_security_options()
    opts.kex = [
        "diffie-hellman-group1-sha1",      # broken: SHA-1 + 1024-bit MODP group
        "diffie-hellman-group14-sha1",     # weak: SHA-1 KEX
        "ecdh-sha2-nistp256",              # classical ECDH, quantum-vulnerable
    ]
    opts.ciphers = ["3des-cbc", "arcfour", "aes128-cbc"]   # weak / broken ciphers
    opts.digests = ["hmac-md5", "hmac-sha1"]               # broken MACs
    return client


def load_host_key() -> paramiko.RSAKey:
    # RSA host key loaded from embedded (placeholder) PEM
    return paramiko.RSAKey.from_private_key(io.StringIO(DEMO_RSA_PRIVATE_KEY))


# --------------------------------------------------------------------------
# Legacy TLS
# --------------------------------------------------------------------------
def legacy_tls_context() -> ssl.SSLContext:
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLSv1)               # TLS 1.0
    ctx.set_ciphers("DES-CBC3-SHA:RC4-MD5:AES128-SHA")     # weak / export-grade suites
    ctx.check_hostname = False                             # hostname check disabled
    ctx.verify_mode = ssl.CERT_NONE                        # certificate validation disabled
    return ctx


def open_tls(host: str, port: int = 443):
    raw = socket.create_connection((host, port))
    return legacy_tls_context().wrap_socket(raw)
