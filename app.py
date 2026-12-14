"""CipherGlass: local-only Python HTTP application."""
import argparse
import base64
import hashlib
import io
import json
import secrets
from time import perf_counter
import webbrowser
import zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from cryptography.exceptions import InvalidTag
from crypto_core import generate_keys, encrypt_file, decrypt_file, MAX_SIZE, MAX_BLOB

WEB = Path(__file__).resolve().parent / 'web'
TOKEN = secrets.token_urlsafe(32)
MAX_REQUEST = 14_000_000

def b64(data):
    return base64.b64encode(data).decode('ascii')

def decode(value, limit):
    if not isinstance(value, str) or len(value) > 4*((limit+2)//3):
        raise ValueError('Ukuran data melebihi batas.')
    data = base64.b64decode(value, validate=True)
    if len(data) > limit:
        raise ValueError('Ukuran data melebihi batas.')
    return data

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass  # do not log document names or requests

    def allowed_host(self):
        return self.headers.get('Host') == f'127.0.0.1:{self.server.server_port}'

    def send_data(self, status, data, mime):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)

    def reply(self, status, obj):
        self.send_data(status, json.dumps(obj, ensure_ascii=False).encode(), 'application/json; charset=utf-8')

    def do_GET(self):
        if not self.allowed_host():
            return self.reply(403, {'error':'Akses lokal saja.'})
        files = {'/': ('index.html', 'text/html'), '/style.css': ('style.css', 'text/css'), '/ui.js': ('ui.js', 'text/javascript')}
        if self.path not in files:
            return self.reply(404, {'error':'Tidak ditemukan.'})
        name, mime = files[self.path]
        data = (WEB/name).read_bytes()
        if self.path == '/':
            data = data.replace(b'__SESSION_TOKEN__', TOKEN.encode())
            if getattr(self.server, 'desktop_mode', False):
                data = data.replace(b'<head>', b'<head><meta name="cipher-desktop" content="1">')
        self.send_data(200, data, mime+'; charset=utf-8')

    def do_POST(self):
        if not self.allowed_host() or self.headers.get('Origin') != f'http://127.0.0.1:{self.server.server_port}' or not secrets.compare_digest(self.headers.get('X-Cipher-Token',''), TOKEN):
            return self.reply(403, {'error':'Sesi tidak valid. Muat ulang aplikasi.'})
        if self.path not in ('/api/keys','/api/encrypt','/api/decrypt'):
            return self.reply(404, {'error':'Tidak ditemukan.'})
        try:
            n = int(self.headers.get('Content-Length','0'))
            if not 0 < n <= MAX_REQUEST:
                return self.reply(413, {'error':'Ukuran permintaan melebihi batas.'})
            self.connection.settimeout(30)
            obj = json.loads(self.rfile.read(n))
            if self.path == '/api/keys':
                pw = obj['password']
                if not isinstance(pw,str) or not 8 <= len(pw) <= 256:
                    raise ValueError('Password harus 8 sampai 256 karakter.')
                started = perf_counter()
                pub, priv = generate_keys(pw)
                elapsed = (perf_counter() - started) * 1000
                out = io.BytesIO()
                with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
                    z.writestr('public.pem',pub)
                    z.writestr('private.pem',priv)
                result = {'name':'cipherglass-keys.zip','data':b64(out.getvalue()),'message':'Pasangan kunci RSA berhasil dibuat.'}
            elif self.path == '/api/encrypt':
                data = decode(obj['data'],MAX_SIZE)
                name = obj['name']
                key = decode(obj['key'],65536)
                started = perf_counter()
                blob = encrypt_file(data,name,key)
                elapsed = (perf_counter() - started) * 1000
                result = {'name':name+'.rsa','data':b64(blob),'hash':hashlib.sha256(data).hexdigest(),'size':len(blob),'message':'Enkripsi berhasil.'}
            else:
                data = decode(obj['data'],MAX_BLOB)
                key = decode(obj['key'],65536)
                started = perf_counter()
                name, plain = decrypt_file(data,key,obj['password'])
                elapsed = (perf_counter() - started) * 1000
                result = {'name':name,'data':b64(plain),'hash':hashlib.sha256(plain).hexdigest(),'size':len(plain),'message':'Dekripsi dan autentikasi berhasil.'}
            result['duration_ms'] = elapsed
            self.reply(200,result)
        except InvalidTag:
            self.reply(400,{'error':'Autentikasi gagal. File terenkripsi telah berubah atau rusak.'})
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
            self.reply(400,{'error':'Operasi ditolak. Periksa format file, ukuran, kunci RSA 2048-bit, dan password.'})
        except Exception:
            self.reply(500,{'error':'Operasi gagal. Tidak ada file sumber yang diubah.'})

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8765)
    parser.add_argument('--no-browser',action='store_true')
    args=parser.parse_args()
    with HTTPServer(('127.0.0.1',args.port),Handler) as server:
        url=f'http://127.0.0.1:{server.server_port}'
        print(f'CipherGlass berjalan di {url}\nTekan Ctrl+C untuk menghentikan server.',flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print('\nServer dihentikan.')

if __name__=='__main__':
    main()
