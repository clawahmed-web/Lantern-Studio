"""One short-lived local pairing, bound only to the host's selected interface."""
from datetime import datetime, timedelta, timezone
from ipaddress import IPv4Address
from pathlib import Path
from socketserver import BaseRequestHandler, ThreadingTCPServer
from tempfile import TemporaryDirectory
from threading import Lock, Thread, BoundedSemaphore
import json
import os
import re
import secrets
import ssl
import struct
import time


class Refused(Exception):
    pass


def same(value, expected):
    return bool(expected and isinstance(value, str) and value.isascii() and
                secrets.compare_digest(value, expected))


def identity(ip):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization as ser
    from cryptography.hazmat.primitives.asymmetric import ec
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, 'Lantern local')])
    now = datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=2)).not_valid_after(now + timedelta(minutes=12))
            .add_extension(x509.SubjectAlternativeName([x509.IPAddress(IPv4Address(ip))]), False)
            .sign(key, hashes.SHA256()))
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    with TemporaryDirectory() as tmp:
        pem = Path(tmp) / 'local.pem'
        pem.touch(mode=0o600)
        pem.write_bytes(cert.public_bytes(ser.Encoding.PEM) +
                        key.private_bytes(ser.Encoding.PEM,ser.PrivateFormat.PKCS8,ser.NoEncryption()))
        ctx.load_cert_chain(pem)
    return ctx, cert.fingerprint(hashes.SHA256()).hex()


GRANTS = {'view': ('view',), 'control': ('view','control'), 'media': ('view','media')}


class Meeting:
    def __init__(self, owner, scope='view'):
        if not isinstance(scope,str) or scope not in GRANTS:
            raise Refused()
        self.scope = scope
        self.device = None
        self.revoked_until = 0
        self.sequence = 0
        self.cue = None
        self.owner = owner
        self.invite = secrets.token_hex(16)
        self.guest = None
        self.code = None
        self.accepted = set()
        self.lock = Lock()
        self.closed = False
        self.start = self.seen = self.phone_seen = time.monotonic()
        self.expires = int(time.time()) + 120

    @property
    def paired(self):
        return self.accepted == {'computer', 'phone'}

    def expired(self):
        now = time.monotonic()
        return (self.closed or now-self.start >= 600 or now-self.seen >= 30 or
                (not self.paired and (now-self.start >= 120 or time.time() >= self.expires)))

    def close(self):
        self.closed = True
        self.invite = self.guest = self.code = None
        self.device = self.owner = None
        self.accepted.clear()
        self.cue = None

    def request(self, role, data):
        with self.lock:
            if self.expired() or not isinstance(data, dict):
                raise Refused()
            action = data.get('action')
            token = data.get('token')
            if role == 'computer':
                if not same(token, self.owner):
                    raise Refused()
                self.seen = time.monotonic()
            elif role == 'phone' and action == 'join' and self.guest is None:
                if not same(data.get('invite'), self.invite) or not isinstance(token,str) or not re.fullmatch('[0-9a-f]{64}',token):
                    raise Refused()
                self.guest = token
                # Random public handle per invitation, never a permanent device ID.
                self.device = secrets.token_hex(4).upper()
                self.invite = None
                self.code = str(secrets.randbelow(1000000)).zfill(6)
            elif role != 'phone' or not same(token, self.guest):
                raise Refused()

            if role == 'phone':
                self.phone_seen = time.monotonic()
            if action == 'revoke':
                if role != 'computer' or not self.paired or not same(data.get('device'), self.device):
                    raise Refused()
                # Refuse all subsequent actions. Keep the port briefly for a final refusal.
                self.revoked_until = time.monotonic()+6
                self.close()
                return {'state':'revoked'}
            if action == 'close':
                self.close()
                return {'state':'closed'}
            if action == 'confirm':
                if not same(data.get('code'), self.code) or data.get('scope') != self.scope:
                    self.close()
                    raise Refused()
                self.accepted.add(role)
            elif action in ('cue','read'):
                if not self.allows('view') or type(data.get('sequence')) is not int:
                    raise Refused()
                if action == 'cue':
                    value = data.get('text')
                    if (role != 'computer' or self.cue is not None or data['sequence'] != self.sequence+1
                            or not isinstance(value,str) or not 0 < len(value) <= 240 or not value.strip()
                            or any(ord(c)<32 and c!='\n' or 0xd800<=ord(c)<=0xdfff for c in value)):
                        raise Refused()
                    self.sequence += 1
                    self.cue = value
                elif role == 'phone' and data['sequence'] == self.sequence and self.sequence:
                    self.cue = None
                else:
                    raise Refused()
            elif action == 'check':
                if not self.paired or role != 'phone':
                    raise Refused()
                return {'allowed':self.allows(data.get('operation'))}
            elif action not in ('join','status'):
                raise Refused()
            if self.guest is None:
                return {'state':'waiting'}
            if self.paired:
                status = {'state':'paired','device':self.device,'scope':self.scope,'sequence':self.sequence,
                          'unread':self.cue is not None}
                if role == 'computer':
                    status['away'] = time.monotonic()-self.phone_seen > 6
                if role == 'phone' and self.cue is not None:
                    status['cue'] = self.cue
                return status
            return {'state':'compare', 'code':self.code, 'approved':role in self.accepted,'scope':self.scope}

    def allows(self, operation):
        return self.paired and not self.expired() and operation in GRANTS[self.scope]


class PeerHandler(BaseRequestHandler):
    def handle(self):
        self.request.settimeout(4)
        try:
            with self.server.ctx.wrap_socket(self.request, server_side=True) as conn:
                with conn.makefile('rb') as stream:
                    length, = struct.unpack('!I', stream.read(4))
                    if not 0 < length <= 8192:
                        return
                    raw = stream.read(length)
                    if len(raw) != length:
                        return
                    try:
                        reply = self.server.meeting.request('phone',json.loads(raw))
                    except (ValueError,Refused,RecursionError):
                        reply = {'error':'revoked' if self.server.meeting.revoked_until else 'refused'}
                    body = json.dumps(reply).encode()
                    conn.sendall(struct.pack('!I',len(body))+body)
        except (OSError,struct.error):
            return


class LocalPeer(ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = os.name == 'posix'

    def __init__(self, ip, owner, scope):
        self.ctx, self.pin = identity(ip)
        self.meeting = Meeting(owner,scope)
        self.slots = BoundedSemaphore(8)
        super().__init__((ip,3216),PeerHandler)
        self.timeout = .25

    def process_request(self, request, address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        super().process_request(request,address)

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request,address)
        finally:
            self.slots.release()

    def listen(self):
        try:
            while not self.meeting.expired() or time.monotonic() < self.meeting.revoked_until:
                self.handle_request()
        finally:
            with self.meeting.lock:
                self.meeting.close()
            self.server_close()


class Pairing:
    def __init__(self):
        self.guard = Lock()
        self.peer = None

    def stop(self):
        if self.peer:
            with self.peer.meeting.lock:
                self.peer.meeting.revoked_until = 0
                self.peer.meeting.close()
            self.thread.join(1)
            self.peer = None

    def start(self, ip, owner, scope):
        with self.guard:
            if not isinstance(owner,str) or not re.fullmatch('[0-9a-f]{64}',owner):
                raise Refused()
            if self.peer:
                if not self.peer.meeting.expired() and not same(owner,self.peer.meeting.owner):
                    raise Refused()
                self.stop()
            peer = self.peer = LocalPeer(ip,owner,scope)
            self.thread = Thread(target=peer.listen,daemon=True)
            self.thread.start()
            return {'invitation':f'F2:{ip}:{peer.meeting.expires}:{peer.meeting.invite}:{peer.pin}'}

    def dispatch(self, data):
        with self.guard:
            if not self.peer:
                raise Refused()
            reply = self.peer.meeting.request('computer',data)
            if self.peer.meeting.closed and reply.get('state') != 'revoked':
                self.stop()
            return reply
