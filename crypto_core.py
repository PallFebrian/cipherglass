import os
import json
import hashlib
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MAX_SIZE = 10_000_000  # 10 MB (decimal)
MAGIC = b'RSAMED01'
EXTENSIONS = {'.pdf', '.docx', '.xlsx', '.pptx', '.doc', '.txt', '.csv', '.json', '.md', '.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp', '.mp4', '.mkv', '.avi', '.mov', '.webm', '.mp3', '.wav', '.flac', '.ogg', '.m4a', '.aac'}
MAX_BLOB = MAX_SIZE + 8192
OAEP = padding.OAEP(mgf=padding.MGF1(hashes.SHA256()),
                    algorithm=hashes.SHA256(), label=None)


def generate_keys(password):
    if not password:
        raise ValueError('Password kunci privat wajib diisi.')
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return (private.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo),
        private.private_bytes(serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.BestAvailableEncryption(password.encode('utf-8'))))


def read_limited(path, limit):
    with open(path, 'rb') as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError('Ukuran file melebihi batas.')
    return data


def check_file(data, name):
    if not isinstance(name, str) or not name or len(name.encode('utf-8')) > 1024:
        raise ValueError('Nama file tidak valid.')
    if any(c in name for c in '/\\:') or any(ord(c) < 32 for c in name):
        raise ValueError('Nama file tidak aman.')
    if Path(name).suffix.lower() not in EXTENSIONS:
        raise ValueError('Format file tidak didukung.')
    if len(data) > MAX_SIZE:
        raise ValueError('Ukuran file maksimal 10 MB.')


def encrypt_file(data, name, public_pem):
    check_file(data, name)
    public = serialization.load_pem_public_key(public_pem)
    if not isinstance(public, rsa.RSAPublicKey) or public.key_size != 2048:
        raise ValueError('Gunakan kunci publik RSA 2048 bit.')
    key = AESGCM.generate_key(bit_length=256)
    nonce = os.urandom(12)
    wrapped = public.encrypt(key, OAEP)
    header = MAGIC + wrapped + nonce
    metadata = json.dumps({'name': name}, ensure_ascii=False).encode('utf-8')
    payload = len(metadata).to_bytes(4, 'big') + metadata + data
    return header + AESGCM(key).encrypt(nonce, payload, header)


def decrypt_file(blob, private_pem, password):
    if not (296 <= len(blob) <= MAX_BLOB) or not blob.startswith(MAGIC):
        raise ValueError('Format RSA Multimedia tidak valid.')
    private = serialization.load_pem_private_key(private_pem, password=password.encode('utf-8'))
    if not isinstance(private, rsa.RSAPrivateKey) or private.key_size != 2048:
        raise ValueError('Gunakan kunci privat RSA 2048 bit.')
    header = blob[:276]
    key = private.decrypt(blob[8:264], OAEP)
    payload = AESGCM(key).decrypt(blob[264:276], blob[276:], header)
    n = int.from_bytes(payload[:4], 'big')
    if not 0 < n <= 6144 or 4+n > len(payload):
        raise ValueError('Metadata tidak valid.')
    name = json.loads(payload[4:4+n])['name']
    data = payload[4+n:]
    check_file(data, name)
    return name, data


def save_new(path, data):
    # Never overwrite an existing file.
    with open(path, 'xb') as f:
        f.write(data)

