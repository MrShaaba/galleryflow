import json
import http.client
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from server import Handler


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.http = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        cls.thread = threading.Thread(target=cls.http.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = 'http://127.0.0.1:' + str(cls.http.server_port)

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown(); cls.http.server_close(); cls.thread.join()

    def request(self, path, data=None):
        req = urllib.request.Request(self.url + path, data=data, headers={'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(req) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as error:
            with error:
                return error.code, error.read()

    def test_preset_roundtrip(self):
        code, body = self.request('/api/presets')
        self.assertEqual(code, 200)
        presets = json.loads(body)
        for preset in presets:
            code, body = self.request('/api/solve', json.dumps(preset['scenario']).encode())
            self.assertEqual(code, 200)
            self.assertIn('status', json.loads(body))

    def test_malformed_json_and_structure(self):
        for body in [b'{', b'null', b'[]', b'{}', b'{"x":NaN}']:
            code, payload = self.request('/api/solve', body)
            self.assertEqual(code, 400)
            self.assertIn('error', json.loads(payload))

    def test_size_bound(self):
        connection = http.client.HTTPConnection('127.0.0.1', self.http.server_port)
        connection.putrequest('POST', '/api/solve')
        connection.putheader('Content-Length', '1048577')
        connection.endheaders()
        response = connection.getresponse()
        self.assertEqual(response.status, 413)
        response.read(); connection.close()

    def test_static_surface_and_unknown_path(self):
        for path in ['/', '/style.css', '/app.js', '/api/health']:
            self.assertEqual(self.request(path)[0], 200)
        for path in ['/engine.py', '/../engine.py', '/presets.json', '/api/missing']:
            self.assertEqual(self.request(path)[0], 404)


if __name__ == '__main__': unittest.main()
