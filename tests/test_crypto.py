import unittest
from pathlib import Path
from crypto_core import *

class TestRSA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub, cls.priv = generate_keys('uji-password')
    def roundtrip(self, name, data):
        blob = encrypt_file(data, name, self.pub)
        self.assertEqual(decrypt_file(blob, self.priv, 'uji-password'), (name, data))
    def test_pdf(self): self.sample('contoh.pdf')
    def test_text(self): self.sample('contoh.txt')
    def test_image(self): self.sample('gambar.png')
    def test_audio(self): self.sample('audio.wav')
    def test_video(self): self.sample('video.mp4')
    def sample(self, name): self.roundtrip(name, (Path(__file__).resolve().parents[1]/'examples'/name).read_bytes())
    def test_limit(self): self.roundtrip('besar.txt', b'a'*MAX_SIZE)
    def test_over_limit(self):
        with self.assertRaises(ValueError): encrypt_file(b'a'*(MAX_SIZE+1), 'besar.txt', self.pub)
    def test_tamper(self):
        b=encrypt_file(b'hello','a.txt',self.pub)
        with self.assertRaises(Exception): decrypt_file(b[:-1]+bytes([b[-1]^1]),self.priv,'uji-password')
    def test_wrong_password(self):
        b=encrypt_file(b'hello','a.txt',self.pub)
        with self.assertRaises(ValueError): decrypt_file(b,self.priv,'salah')
    def test_wrong_key(self):
        _, other=generate_keys('uji-password')
        with self.assertRaises(ValueError): decrypt_file(encrypt_file(b'a','a.txt',self.pub),other,'uji-password')
    def test_no_overwrite(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'file.txt'; save_new(p,b'original')
            with self.assertRaises(FileExistsError): save_new(p,b'new')
            self.assertEqual(p.read_bytes(),b'original')
if __name__=='__main__': unittest.main()
