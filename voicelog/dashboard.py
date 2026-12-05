"""WoT hang dashboard: local server (127.0.0.1 only) shown in an Edge app window."""
import json, os, re, subprocess, sys, threading, time, traceback, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import adat

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, 'dashboard.html')
EDGE = [r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
        r'C:\Program Files\Microsoft\Edge\Application\msedge.exe']
IDLE_LIMIT = 180  # seconds without a ping from the page -> stop

state = {'data': None, 'error': None, 'busy': False, 'ping': time.time()}
lock = threading.Lock()


def rebuild():
    with lock:
        if state['busy']:
            return
        state['busy'] = True
    try:
        state['data'], state['error'] = adat.build(), None
    except Exception:
        state['error'] = traceback.format_exc()
        with open(os.path.join(HERE, 'dashboard.log'), 'a', encoding='utf-8') as f:
            f.write(time.strftime('%Y-%m-%d %H:%M:%S ') + state['error'] + '\n')
    finally:
        state['busy'] = False


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, body, kind, code=200, cache=False):
        self.send_response(code)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'max-age=86400' if cache else 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        state['ping'] = time.time()
        path = self.path.split('?')[0]
        if path == '/':
            with open(PAGE, 'rb') as f:
                return self.send(f.read(), 'text/html; charset=utf-8')
        if path == '/api/adat':
            body = {'kesz': state['data'] is not None and not state['busy'],
                    'hiba': state['error'], 'adat': state['data']}
            return self.send(json.dumps(body).encode('utf-8'), 'application/json')
        m = re.fullmatch(r'/favicon-(\d+)\.png', path)
        if m and os.path.isfile(os.path.join(HERE, 'ikon', 'ikon-%s.png' % m.group(1))):
            with open(os.path.join(HERE, 'ikon', 'ikon-%s.png' % m.group(1)), 'rb') as f:
                return self.send(f.read(), 'image/png', cache=True)
        if path == '/favicon.ico':
            with open(os.path.join(HERE, 'ikon', 'ikon.ico'), 'rb') as f:
                return self.send(f.read(), 'image/x-icon', cache=True)
        if path == '/api/ping':
            return self.send(b'ok', 'text/plain')
        m = re.fullmatch(r'/wav/(\d+)\.wav', path)
        if m:
            wav = os.path.join(HERE, 'wav', '%s.wav' % m.group(1))
            if os.path.isfile(wav):
                with open(wav, 'rb') as f:
                    return self.send(f.read(), 'audio/wav', cache=True)
        m = re.fullmatch(r'/ikon/([A-Za-z0-9_\-]+)\.png', path)
        if m:
            png = adat.tank_icon(m.group(1))
            if png:
                return self.send(png, 'image/png', cache=True)
        self.send(b'nincs', 'text/plain', 404)

    def do_POST(self):
        state['ping'] = time.time()
        if self.path == '/api/frissit':
            threading.Thread(target=rebuild, daemon=True).start()
            return self.send(b'ok', 'text/plain')
        self.send(b'nincs', 'text/plain', 404)


def open_window(url):
    edge = next((p for p in EDGE if os.path.isfile(p)), None)
    if not edge:
        webbrowser.open(url)
        return
    profile = os.path.join(HERE, 'tools', 'edge-profil')
    subprocess.Popen([edge, '--app=' + url, '--user-data-dir=' + profile, '--no-first-run',
                      '--no-default-browser-check', '--window-size=1400,900'])


def main():
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=rebuild, daemon=True).start()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = 'http://127.0.0.1:%d/' % server.server_address[1]
    if '--nincs-ablak' in sys.argv:
        print(url, flush=True)
    else:
        open_window(url)
    while time.time() - state['ping'] < IDLE_LIMIT:
        time.sleep(5)
    server.shutdown()


if __name__ == '__main__':
    main()
