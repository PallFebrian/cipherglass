import base64
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from app import TOKEN
from desktop_save import SaveBridge


class TestNativeSave(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'hasil.pdf'
        self.url = 'http://127.0.0.1:1234/'
        self.bridge = SaveBridge(SimpleNamespace(SAVE_DIALOG=30), self.url)
        self.bridge._window = SimpleNamespace(get_current_url=lambda: self.url,
            create_file_dialog=lambda *a, **kw: (str(self.path),))

    def test_save_bytes(self):
        raw = b'%PDF-test\x00\xff' * 100
        ident = self.bridge.save_begin(TOKEN, 'hasil.pdf', len(raw))['id']
        for block in (raw[:400], raw[400:]):
            self.bridge.save_chunk(TOKEN, ident, base64.b64encode(block).decode())
        self.bridge.save_finish(TOKEN, ident)
        self.assertEqual(self.path.read_bytes(), raw)

    def test_cancel_dialog(self):
        self.bridge._window.create_file_dialog = lambda *a, **kw: None
        self.assertTrue(self.bridge.save_begin(TOKEN, 'hasil.pdf', 0)['cancelled'])
        self.assertFalse(self.path.exists())

    def test_no_overwrite(self):
        self.path.write_bytes(b'original')
        with self.assertRaises(ValueError):
            self.bridge.save_begin(TOKEN, 'hasil.pdf', 0)
        self.assertEqual(self.path.read_bytes(), b'original')

    def test_wrong_token_and_origin(self):
        with self.assertRaises(ValueError):
            self.bridge.save_begin('bad', 'hasil.pdf', 0)
        self.url = 'https://example.com/'
        with self.assertRaises(ValueError):
            self.bridge.save_begin(TOKEN, 'hasil.pdf', 0)

    def test_incomplete_and_cancelled_transfer(self):
        ident = self.bridge.save_begin(TOKEN, 'hasil.pdf', 10)['id']
        with self.assertRaises(ValueError):
            self.bridge.save_finish(TOKEN, ident)
        self.assertFalse(self.path.exists())
        ident = self.bridge.save_begin(TOKEN, 'hasil.pdf', 10)['id']
        self.bridge.save_cancel(TOKEN, ident)
        self.assertFalse(self.path.exists())
