"""Native save bridge: no navigation, no automatic overwrite."""
import base64
import re
import secrets
from pathlib import Path
from threading import Lock
from app import TOKEN

MAX_SAVE = 101_000_000
CHUNK = 512 * 1024


class SaveBridge:
    def __init__(self, webview, url):
        self._webview = webview
        self._url = url
        self._window = None
        self._pending = None
        self._lock = Lock()

    def _authorize(self, token):
        if not isinstance(token, str) or not secrets.compare_digest(token, TOKEN):
            raise ValueError('Sesi tidak valid.')
        if self._window.get_current_url() != self._url:
            raise ValueError('Halaman tidak valid.')

    def save_begin(self, token, name, size):
        self._authorize(token)
        if not isinstance(size, int) or not 0 <= size <= MAX_SAVE:
            raise ValueError('Ukuran hasil tidak valid.')
        name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', '_', str(name)).strip(' .') or 'hasil.bin'
        with self._lock:
            if self._pending is not None:
                raise ValueError('Penyimpanan lain masih berlangsung.')
            dialog = (self._webview.FileDialog.SAVE if hasattr(self._webview, 'FileDialog') else self._webview.SAVE_DIALOG)
            chosen = self._window.create_file_dialog(dialog, save_filename=name)
            if not chosen:
                return {'cancelled': True}
            path = Path(chosen if isinstance(chosen, str) else chosen[0])
            if path.exists():
                raise ValueError('File sudah ada. Pilih nama lain agar tidak tertimpa.')
            ident = secrets.token_hex(16)
            self._pending = (ident, path, size, bytearray())
            return {'id': ident}

    def _get(self, ident):
        if self._pending is None or self._pending[0] != ident:
            raise ValueError('Sesi penyimpanan tidak valid.')
        return self._pending

    def save_chunk(self, token, ident, encoded):
        self._authorize(token)
        if not isinstance(encoded, str) or len(encoded) > 4*((CHUNK+2)//3):
            raise ValueError('Potongan data terlalu besar.')
        data = base64.b64decode(encoded, validate=True)
        with self._lock:
            _, _, size, buffer = self._get(ident)
            if len(data) > CHUNK or len(buffer)+len(data) > size:
                raise ValueError('Ukuran data tidak sesuai.')
            buffer.extend(data)
        return True

    def save_finish(self, token, ident):
        self._authorize(token)
        with self._lock:
            _, path, size, buffer = self._get(ident)
            try:
                if len(buffer) != size:
                    raise ValueError('Data belum lengkap.')
                created = False
                try:
                    with path.open('xb') as out:
                        created = True
                        out.write(buffer)
                except Exception:
                    if created:
                        path.unlink(missing_ok=True)
                    raise
                return {'name': path.name}
            finally:
                self._pending = None

    def save_cancel(self, token, ident):
        self._authorize(token)
        with self._lock:
            if self._pending is not None and self._pending[0] == ident:
                self._pending = None
        return True
