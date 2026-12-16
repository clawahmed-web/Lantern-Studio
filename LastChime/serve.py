"""Serve the performance and optional downloads only, no directory listings."""
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse
from functools import lru_cache
import gzip,sys
root=Path(__file__).resolve().parent
routes={'/':'index.html','/index.html':'index.html','/play':'index.html','/download':'index.html','/studio':'Studio-Chime.html','/project':'LastChime.lantern','/kit':'LastChime.zip'}
@lru_cache(12)
def asset(path,stamp,compressed):
    data=path.read_bytes()
    return gzip.compress(data,compresslevel=5) if compressed else data
class Service(BaseHTTPRequestHandler):
    def do_HEAD(self):self.do_GET()
    def do_GET(self):
        key=urlparse(self.path).path
        if key not in routes:return self.send_error(404)
        file=root/routes[key]
        if not file.is_file():return self.send_error(404)
        inline=key in ['/','/play','/index.html','/studio']
        compressed='gzip' in self.headers.get('Accept-Encoding','') and inline
        data=asset(file,file.stat().st_mtime_ns,compressed)
        self.send_response(200)
        self.send_header('Content-Type','text/html; charset=utf-8' if inline else 'application/octet-stream')
        if not inline:self.send_header('Content-Disposition','attachment; filename="'+('LastChime.html' if key=='/download' else file.name)+'"')
        if compressed:self.send_header('Content-Encoding','gzip')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        if self.command=='GET':self.wfile.write(data)
if __name__=='__main__':
    ThreadingHTTPServer(('0.0.0.0',int(sys.argv[1]) if len(sys.argv)>1 else 3000),Service).serve_forever()
