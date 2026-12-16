"""Optional loopback editor. Only lists addresses of this PC on explicit request."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path
from pairing.session import Pairing, Refused
import json
import socket
import subprocess
import sys

LAN = tuple(map(IPv4Network, ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')))

def local_rows():
    if sys.platform == 'win32':
        # Built into Windows. No elevation, network scans or user-supplied command text.
        cmd = (
            '[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false);'
            '$rows=Get-NetIPAddress -AddressFamily IPv4 -AddressState Preferred '
            '| Select-Object InterfaceAlias,IPAddress;'
            'ConvertTo-Json -Compress -InputObject @($rows)'
        )
        raw = subprocess.check_output(
            ['powershell.exe','-NonInteractive','-NoProfile','-Command',cmd],
            timeout=5, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
        return [(r['InterfaceAlias'],r['IPAddress']) for r in json.loads(raw)]
    try:
        import psutil
    except ImportError:
        return []
    stats = psutil.net_if_stats()
    return [(name,a.address) for name, addresses in psutil.net_if_addrs().items()
            if name in stats and stats[name].isup for a in addresses if a.family==socket.AF_INET]

def private_addresses(rows):
    result, seen = [], set()
    for name, text in rows:
        try:
            ip = IPv4Address(text)
        except ValueError:
            continue
        if ip in seen or not any(ip in block for block in LAN):
            continue
        seen.add(ip)
        result.append({'name':str(name)[:80], 'ip':str(ip)})
    return result

class Editor(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def send_bytes(self,body,mime):
        self.send_response(200)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get('Host') != self.server.authority or self.path != '/':
            return self.send_error(404)
        code = Path(__file__).with_name('Studio.html').read_bytes()
        mark = b'<!--author--><meta name="local-pair" content="1"><!--/author-->'
        self.send_bytes(code.replace(b'<style>',mark+b'<style>',1),'text/html; charset=utf-8')

    def pair(self):
        if (self.headers.get('Host') != self.server.authority or
            self.headers.get('Origin') != 'http://'+self.server.authority or
            self.headers.get('X-Lantern-Pair') != 'session' or
            self.headers.get_content_type() != 'application/json' or
            self.headers.get('Transfer-Encoding') is not None):
            return self.send_error(403)
        try:
            size = int(self.headers.get('Content-Length','0'))
            if not 0 < size <= 8192:
                raise Refused()
            data = json.loads(self.rfile.read(size))
            if not isinstance(data,dict):
                raise Refused()
            if data.get('action')=='start':
                ip = data.get('ip')
                if not isinstance(ip,str) or not private_addresses([('',ip)]):
                    raise Refused()
                # bind() only succeeds on an address assigned to this computer.
                reply = self.server.pairing.start(ip,data.get('token'),data.get('scope','view'))
            else:
                reply = self.server.pairing.dispatch(data)
        except ImportError:
            reply = {'error':'dependency'}
        except OSError:
            reply = {'error':'unavailable'}
        except (Refused,ValueError,TypeError,RecursionError):
            reply = {'error':'refused'}
        self.send_bytes(json.dumps(reply).encode(),'application/json')

    def do_POST(self):
        if self.path == '/pair/session':
            return self.pair()
        if (self.headers.get('Host') != self.server.authority or
            self.headers.get('Origin') != 'http://'+self.server.authority or
            self.headers.get('X-Lantern-Pair') != 'interfaces' or
            self.headers.get('Content-Length') != '0' or
            self.headers.get('Transfer-Encoding') is not None or self.path != '/pair/addresses'):
            return self.send_error(403)
        try:
            rows = private_addresses(self.server.rows())
        except (OSError,subprocess.SubprocessError,ValueError,KeyError,TypeError):
            rows = []
        self.send_bytes(json.dumps(rows).encode(),'application/json')

def local_server(port=0, rows=local_rows):
    server = ThreadingHTTPServer(('127.0.0.1',port),Editor)
    server.authority = '127.0.0.1:'+str(server.server_port)
    server.rows = rows
    server.pairing = Pairing()
    return server

if __name__=='__main__':
    with local_server(3215) as server:
        print('http://'+server.authority+'/',flush=True)
        try:
            server.serve_forever()
        finally:
            server.pairing.stop()
