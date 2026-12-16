"""Render the original score, foley and Arabic dialogue locally using Piper Kareem."""
import os,sys,subprocess,json,hashlib,wave,io,math
from pathlib import Path
from story import nodes
if 'PIPER_HOME' in os.environ:sys.path.insert(0,str(Path(os.environ['PIPER_HOME'])/'deps'))
os.environ['OPENBLAS_NUM_THREADS']='1'
import onnxruntime as ort
options=ort.SessionOptions
def single():
    o=options()
    o.intra_op_num_threads=o.inter_op_num_threads=1
    o.log_severity_level=3
    return o
ort.SessionOptions=single
from piper_tts import PiperVoice,SynthesisConfig
import numpy as np
out=Path('work');out.mkdir(exist_ok=True)
model=PiperVoice.load(str(Path(os.environ.get('PIPER_HOME','.'))/'ar_JO-kareem-medium.onnx'))
freq=22050
# Timbres are synthetic variations on a single Arabic voice.
def say(person,text):
    pitch,pace={'y':(1.115,1.035),'n':(.89,.97),'m':(.96,1.08),'s':(.81,.96),'t':(1.29,1.095),'b':(1.18,.99)}[person]
    cached=out/(hashlib.sha256((person+text).encode()).hexdigest()[:16]+'.wav')
    if not cached.exists():
        with wave.open(str(cached),'wb') as wav:
            model.synthesize_wav(text,wav,syn_config=SynthesisConfig(length_scale=pitch/pace,noise_scale=.44,noise_w_scale=.25,volume=.95,sentence_silence=.16))
    with wave.open(str(cached),'rb') as wav:
        samples=np.frombuffer(wav.readframes(wav.getnframes()),dtype='<i2').astype(float)
    signal=np.interp(np.arange(0,len(samples),pitch),np.arange(len(samples)),samples)
    signal=signal/(np.max(np.abs(signal))+1)*.86
    if person in 'sb':
        echo=int(freq*.119)
        signal[echo:]+=signal[:-echo]*.15
    return signal
def tone(track,start,length,hz,strength,bright=0):
    a=int(start*freq);b=min(len(track),a+int(length*freq))
    if a>=b:return
    x=np.arange(b-a)/freq
    y=2*math.pi*hz*x
    signal=np.sin(y)+.23*np.sin(2.003*y)+bright*np.sin(3.98*y)
    track[a:b]+=strength*signal*np.minimum(1,x*75)*np.exp(-4*x/length)
for node in nodes:
    lines=[say(*line) for line in node['lines']]
    pad=np.zeros(int(freq*.18))
    gap=np.zeros(int(freq*.33))
    node['at']=[0,round((len(pad)+len(lines[0])+len(gap))/freq,3)]
    trail=1.6 if node['ending'] else .63
    voice=np.concatenate([pad,lines[0],gap,lines[1],np.zeros(int(freq*trail))])
    env=[]
    for i in range(0,len(voice),882):
        v=voice[i:i+882]
        env.append(int(min(9,np.sqrt((v*v).mean())*80)))
    node['lip']=''.join(map(str,env))
    notes=[0,7,12,16,19,14,7]
    root=196*2**([0,2,-2,-5,5,0][node['act']-1]/12)
    tone(voice,0,2.8,root,.066)
    tone(voice,0,.75,root*4,.055,.3)
    dur=len(voice)/freq
    for k,n in enumerate(notes):
        tone(voice,.03+k*.71,1.45,root*2**(n/12),.016,.2)
    for k,n in enumerate([7,12,16,19,24] if node['ending'] else [7,12]):
        tone(voice,dur-trail+.02+k*.18,1.85,root*2**(n/12),.092,.21)
    voice[-7000:]*=np.linspace(1,0,7000)
    mp3=out/(node['key']+'.mp3')
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','f32le','-ar',str(freq),'-ac','1','-i','pipe:0','-codec:a','libmp3lame','-b:a','48k',str(mp3)],input=voice.astype('<f4').tobytes(),check=True)
    node['length']=round(dur,3)
    print(node['key'],node['length'],flush=True)
(out/'cues.json').write_text(json.dumps({n['key']:{k:n[k] for k in ('length','at','lip')} for n in nodes}))
