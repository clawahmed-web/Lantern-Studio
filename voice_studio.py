"""Optional loopback-only recording studio for Lantern, with eSpeak NG (GPLv3+).

Run with Python 3.10+ and espeakng-loader==0.2.4. No voice weights,
installer or speech binaries are embedded in Lantern or its exports.
"""
import ctypes as C
from io import BytesIO
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import wave, threading, secrets, json, base64

# Layout of espeak_EVENT in speak_lib.h. Only type 7 carries an inline
# phoneme name. The union's pointer member controls alignment on Win64.
class EventValue(C.Union):
    _fields_=[('number',C.c_int),('name',C.c_void_p),('symbol',C.c_char*8)]

class Event(C.Structure):
    _fields_=[('kind',C.c_int),('id',C.c_uint),('start',C.c_int),('length',C.c_int),
              ('ms',C.c_int),('sample',C.c_int),('user',C.c_void_p),('value',EventValue)]

LIMIT=16_000_000

class Speech:
    def __init__(self):
        import espeakng_loader as loader
        lib=self.lib=loader.load_library()
        self.lock=threading.Lock()
        if not lib: raise RuntimeError('Missing eSpeak NG')
        path=str(Path(loader.get_data_path()).parent).encode()
        init=lib.espeak_Initialize
        init.argtypes=(C.c_int,C.c_int,C.c_char_p,C.c_int)
        # AUDIO_OUTPUT_SYNCHRONOUS, DONT_EXIT and phoneme events
        self.rate=init(2,0,path,0x8001)
        if self.rate<=0:raise RuntimeError('Missing voice data')
        self.parts=bytearray()
        self.units=[]
        self.offset=0
        @C.CFUNCTYPE(C.c_int,C.POINTER(C.c_short),C.c_int,C.POINTER(Event))
        def gather(samples,n,events):
            if samples and n>0:self.parts.extend(C.string_at(samples,n*2))
            if events:
                i=0
                while events[i].kind and i<4096:
                    event=events[i]
                    if event.kind==7:
                        label=event.value.symbol.decode('ascii','replace').strip()
                        if label:self.units.append((round(self.offset+event.ms/1000,4),label))
                    i+=1
            return int(len(self.parts)>LIMIT or len(self.units)>10000)
        self.gather=gather
        lib.espeak_SetSynthCallback.argtypes=[type(gather)]
        lib.espeak_SetSynthCallback.restype=None
        lib.espeak_SetSynthCallback(gather)
        lib.espeak_SetVoiceByName.argtypes=[C.c_char_p]
        if lib.espeak_SetVoiceByName(b'ar'):raise RuntimeError('Arabic voice unavailable')
        lib.espeak_Synth.argtypes=(C.c_char_p,C.c_size_t,C.c_uint,C.c_int,C.c_uint,C.c_uint,C.c_void_p,C.c_void_p)
    def record(self,lines):
        if not isinstance(lines,list) or not 1<=len(lines)<=120:raise ValueError()
        items=[]
        for row in lines:
            if not isinstance(row,dict) or row.get('lang') not in ('ar','en'):raise ValueError()
            line=row.get('text')
            if not isinstance(line,str) or not line.strip() or '\0' in line:raise ValueError()
            items.append((row['lang'],line))
        if sum(len(line) for _,line in items)>1800:raise ValueError()
        times=[]
        with self.lock:
            self.parts.clear();self.units.clear()
            try:
                for lang,line in items:
                    times.append(round(len(self.parts)/(2*self.rate),4))
                    self.offset=times[-1]
                    if self.lib.espeak_SetVoiceByName(lang.encode('ascii')):raise ValueError()
                    text=line.encode('utf-8')
                    if self.lib.espeak_Synth(text,len(text)+1,0,1,0,0x1001,None,None):raise ValueError()
                    if len(self.parts)>LIMIT:raise ValueError()
                if len(self.parts)<100:raise ValueError()
                buffer=BytesIO()
                with wave.open(buffer,'wb') as w:
                    w.setparams((1,2,self.rate,0,'NONE','NONE'))
                    w.writeframes(self.parts)
                duration=len(self.parts)/(2*self.rate)
                units=sorted((t,u) for t,u in self.units if 0<=t<duration)
                if len(units)>10000:raise ValueError()
                return buffer.getvalue(),times,units
            finally:self.parts.clear();self.units.clear()

class Local(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,data,kind):
        self.send_response(200)
        self.send_header('Content-Type',kind)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.headers.get('Host')!=self.server.authority or self.path!='/':return self.send_error(404)
        html=Path(__file__).with_name('Studio.html').read_bytes()
        flag=b'<!--author--><meta name="local-narration" content="'+self.server.token.encode()+b'"><!--/author-->'
        self.reply(html.replace(b'<style>',flag+b'<style>',1),'text/html; charset=utf-8')
    def do_POST(self):
        if (self.path!='/speech' or self.headers.get('Host')!=self.server.authority or
            self.headers.get('Origin')!='http://'+self.server.authority or
            self.headers.get('X-Lantern')!=self.server.token or
            self.headers.get_content_type()!='application/json'):return self.send_error(403)
        try:
            size=int(self.headers['Content-Length'])
            if not 0<size<=24000:raise ValueError()
            result,times,units=self.server.engine.record(json.loads(self.rfile.read(size)))
        except (TypeError,ValueError):return self.send_error(422)
        payload=dict(wav=base64.b64encode(result).decode('ascii'),times=times,units=units)
        self.reply(json.dumps(payload).encode(),'application/json')
def local_server(port=0):
    engine=Speech()
    srv=ThreadingHTTPServer(('127.0.0.1',port),Local)
    srv.authority='127.0.0.1:'+str(srv.server_port)
    srv.token=secrets.token_hex(24)
    srv.engine=engine
    return srv
if __name__=='__main__':
    with local_server(3214) as server:
        print('http://'+server.authority+'/',flush=True)
        server.serve_forever()
