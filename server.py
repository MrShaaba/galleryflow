"""Loopback-only offline scenario server; Python standard library."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from engine import solve

ROOT = Path(__file__).resolve().parent
PORT = int(os.environ.get('PORT', '4414'))

class Handler(BaseHTTPRequestHandler):
    def reply(self, code, data, mime='application/json; charset=utf-8'):
        payload = data if isinstance(data, bytes) else json.dumps(data, allow_nan=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path == '/api/presets':
            return self.reply(200, json.loads((ROOT / 'presets.json').read_text()))
        if self.path == '/api/health':
            return self.reply(200, {'ok': True, 'project': 'galleryflow'})
        files = {'/': ('index.html', 'text/html; charset=utf-8'), '/app.js': ('app.js', 'text/javascript; charset=utf-8'), '/style.css': ('style.css', 'text/css; charset=utf-8')}
        if self.path not in files:
            return self.reply(404, {'error': 'Not found'})
        name, mime = files[self.path]
        self.reply(200, (ROOT / 'web' / name).read_bytes(), mime)

    def do_POST(self):
        if self.path != '/api/solve':
            return self.reply(404, {'error': 'Not found'})
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 1048576:
                return self.reply(413, {'error': 'Request must contain 1..1048576 bytes'})
            data = json.loads(self.rfile.read(size), parse_constant=lambda x: (_ for _ in ()).throw(ValueError('Non-finite JSON number')))
            self.reply(200, solve(data))
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError) as exc:
            self.reply(400, {'error': str(exc) or 'Invalid scenario'})

if __name__ == '__main__':
    print(f'galleryflow at http://localhost:{PORT}', flush=True)
    ThreadingHTTPServer(('127.0.0.1', PORT), Handler).serve_forever()
