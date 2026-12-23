# -*- coding: utf-8 -*-
"""Minimal Chrome DevTools Protocol client (stdlib only: raw socket websocket) used by the browser tests.
Python 3 only: it is a test tool, not part of the application."""
import base64
import json
import os
import socket
import struct
import urllib.request


class Cdp(object):
    def __init__(self, ws_url, timeout=30):
        host_port, path = ws_url[len('ws://'):].split('/', 1)
        host, port = host_port.split(':')
        self.s = socket.create_connection((host, int(port)), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall(('GET /%s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: %s\r\n'
                        'Sec-WebSocket-Version: 13\r\n\r\n' % (path, host_port, key)).encode())
        buf = b''
        while b'\r\n\r\n' not in buf:
            buf += self.s.recv(4096)
        if b' 101 ' not in buf.split(b'\r\n')[0]:
            raise RuntimeError('websocket upgrade refused: %r' % buf[:80])
        self.rest = buf.split(b'\r\n\r\n', 1)[1]
        self.n = 0

    def _read(self, n):
        while len(self.rest) < n:
            chunk = self.s.recv(65536)
            if not chunk:
                raise RuntimeError('socket closed')
            self.rest += chunk
        out, self.rest = self.rest[:n], self.rest[n:]
        return out

    def _send(self, text):
        data = text.encode('utf-8')
        mask = os.urandom(4)
        head = b'\x81'
        if len(data) < 126:
            head += bytes([0x80 | len(data)])
        elif len(data) < 65536:
            head += bytes([0x80 | 126]) + struct.pack('>H', len(data))
        else:
            head += bytes([0x80 | 127]) + struct.pack('>Q', len(data))
        self.s.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def _recv(self):
        msg = b''
        while True:
            b1, b2 = self._read(2)
            fin, op, ln = b1 & 0x80, b1 & 0x0F, b2 & 0x7F
            if ln == 126:
                ln = struct.unpack('>H', self._read(2))[0]
            elif ln == 127:
                ln = struct.unpack('>Q', self._read(8))[0]
            msg += self._read(ln)
            if fin:
                return msg.decode('utf-8')

    def call(self, method, **params):
        self.n += 1
        self._send(json.dumps({'id': self.n, 'method': method, 'params': params}))
        while True:
            r = json.loads(self._recv())
            if r.get('id') == self.n:
                if 'error' in r:
                    raise RuntimeError('%s: %s' % (method, r['error']))
                return r.get('result', {})

    def eval(self, expression):
        r = self.call('Runtime.evaluate', expression=expression, returnByValue=True, awaitPromise=False)
        if 'exceptionDetails' in r:
            raise RuntimeError('JS exception: %s' % json.dumps(r['exceptionDetails'])[:400])
        return r['result'].get('value')

    def close(self):
        try:
            self.s.close()
        except Exception:
            pass


def new_page(port, url='about:blank'):
    req = urllib.request.Request('http://127.0.0.1:%d/json/new?%s' % (port, url), method='PUT')
    return json.loads(urllib.request.urlopen(req, timeout=10).read().decode())
