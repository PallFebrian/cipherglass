"""Launcher integration test; exercises real loopback HTTP, not a native renderer."""
import base64
import io
import json
import re
import unittest
import zipfile
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from desktop import launch


class TestDesktop(unittest.TestCase):
    def test_launcher_lifecycle_and_api(self):
        test = self

        class FakeWebView:
            settings = {}
            url = None

            def create_window(self, title, url, **kwargs):
                self.url = url
                test.assertIn('CipherGlass', title)
                test.assertEqual(kwargs['min_size'], (760, 600))
                test.assertTrue(url.startswith('http://127.0.0.1:'))

            def start(self, **kwargs):
                test.assertEqual(kwargs['gui'], 'edgechromium')
                test.assertTrue(kwargs['private_mode'])
                test.assertTrue(self.settings['ALLOW_DOWNLOADS'])
                with urlopen(self.url, timeout=5) as r:
                    html = r.read().decode()
                token = re.search(r'name="cipher-token" content="([^"]+)"', html).group(1)
                for file in ('style.css', 'ui.js'):
                    with urlopen(self.url + file, timeout=5) as r:
                        test.assertEqual(r.read(), (Path(__file__).resolve().parents[1] / 'web' / file).read_bytes())

                def post(action, body, valid=True):
                    req = Request(self.url + 'api/' + action, data=json.dumps(body).encode(), headers={
                        'Content-Type': 'application/json', 'Origin': self.url.rstrip('/'),
                        'X-Cipher-Token': token if valid else 'wrong'
                    })
                    with urlopen(req, timeout=10) as r:
                        return json.load(r)

                with test.assertRaises(HTTPError) as denied:
                    post('keys', {'password': 'test-password'}, False)
                with denied.exception as error:
                    test.assertEqual(error.code, 403)
                result = post('keys', {'password': 'test-password'})
                test.assertGreaterEqual(result['duration_ms'], 0)
                with zipfile.ZipFile(io.BytesIO(base64.b64decode(result['data']))) as z:
                    pub = base64.b64encode(z.read('public.pem')).decode()
                    priv = base64.b64encode(z.read('private.pem')).decode()
                for f in (Path(__file__).resolve().parents[1] / 'examples').iterdir():
                    raw = f.read_bytes()
                    enc = post('encrypt', {'name': f.name, 'data': base64.b64encode(raw).decode(), 'key': pub})
                    dec = post('decrypt', {'name': enc['name'], 'data': enc['data'], 'key': priv, 'password': 'test-password'})
                    test.assertEqual(dec['name'], f.name)
                    test.assertEqual(base64.b64decode(dec['data']), raw)
                    test.assertEqual(enc['hash'], dec['hash'])
                    test.assertGreaterEqual(dec['duration_ms'], 0)

        view = FakeWebView()
        launch(view)
        with self.assertRaises((URLError, OSError)):
            urlopen(view.url, timeout=2)


if __name__ == '__main__':
    unittest.main()
