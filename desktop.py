"""Windows desktop launcher for the existing CipherGlass V4.1 interface."""
from http.server import HTTPServer
from threading import Thread
import sys

from app import Handler
from desktop_save import SaveBridge


def launch(webview):
    # Use an available port and keep the original local-only HTTP security checks.
    with HTTPServer(('127.0.0.1', 0), Handler) as server:
        server.desktop_mode = True
        worker = Thread(target=server.serve_forever, name='cipherglass-http', daemon=True)
        worker.start()
        try:
            webview.settings['ALLOW_DOWNLOADS'] = True
            webview.settings['OPEN_EXTERNAL_LINKS_IN_BROWSER'] = False
            url = f'http://127.0.0.1:{server.server_port}/'
            bridge = SaveBridge(webview, url)
            bridge._window = webview.create_window(
                'CipherGlass - Multimedia Security', url=url,
                width=1280, height=850, min_size=(760, 600),
                resizable=True, background_color='#F2F6FA', js_api=bridge,
            )
            # Windows WebView2 renders the same HTML, CSS and JS in a native window.
            webview.start(gui='edgechromium', debug=False, private_mode=True)
        finally:
            server.shutdown()
            worker.join()


def main():
    if sys.platform != 'win32':
        print('Launcher desktop ini ditujukan untuk Windows dengan WebView2.', file=sys.stderr)
        return 1
    try:
        import webview
    except ImportError:
        print(r'Install dulu: .\.venv\Scripts\python.exe -m pip install -r requirements-desktop.txt', file=sys.stderr)
        return 1
    try:
        launch(webview)
    except Exception as exc:
        print(f'Gagal membuka GUI desktop: {exc}', file=sys.stderr)
        print('Pastikan Microsoft Edge WebView2 Runtime sudah terinstal.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
