"""Build a special edition from a clean Lantern editor without modifying it."""
from pathlib import Path
import base64,json,re,hashlib,math,sys
from story import nodes,sets,people
sys.path.insert(0,'..')
from build_story import audience_source
W=Path('work')
cards=json.loads((W/'cards.json').read_text())
cues=json.loads((W/'cues.json').read_text())
def data(path):
    return 'data:audio/mpeg;base64,'+base64.b64encode(path.read_bytes()).decode()
def dump(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
def write(name,text):
    Path(name).write_text(text)
def make_actor(role,n,i):
    size={'y':37,'n':36,'t':19,'s':38,'b':22,'m':32}[role]
    if len(n['roles'])==3:
        target=[36,58,72][i]
        if i==2 and role=='s':target=73;size=23
        if i==2 and role=='m':target=73;size=22
    else:target=[38,63][i]
    if n['act']==6:
        if i==0:target=36
        if i==1:target=58 if len(n['roles'])==3 else 63
    flip=n['key'] in ['book','lift','rope','dive','solo','door','knock','rocket','orbit']
    if flip:target=100-target
    direction=1 if target<50 else -1
    cast_keys=[]
    base={'b':5.8,'t':5.4,'y':2.5 if n['act'] in [3,5] else 0,'s':1 if n['act']==5 else 0}.get(role,0)
    if i==2 and role in 'bs':base=6
    for k in range(math.ceil(cues[n['key']]['length'])+1):
        arrive=max(0,1-k/3)
        x=target-direction*arrive*(7 if i==0 else 1.5 if i==2 else 3)
        if role=='y' and k>=5:x+=direction*min(4,k-5)
        y=84.2-2.5*arrive-i*.66
        lift=base+(.75*math.sin(k*1.15+i) if base else 0)
        if n['key']=='laugh' and i==0 and k in (1,3):lift+=1.22
        yaw=direction*(26+9*math.sin(k*.75+i)) if k<6 else direction*max(5,23-(k-6)*3)
        if n['key']=='orbit' and role=='b':lift+=min(5,k*.37)
        cast_keys.append(dict(x=round(x/100,6),y=round(y/100,6),size=size/100,lift=round(lift,3),yaw=round(yaw,2)))
    return dict(id='chime-'+role,name=people[role][0],chimeRole=role,src=cards[role],interval=1000,ease='smooth',
                shortTurn=True,keys=cast_keys,**cast_keys[0])
def make(n):
    code=n['key']
    num=n['num'];act=n['act']
    world,place=sets[act-1]
    cue=cues[code]
    lines=[dict(speaker=people[r][0],text=t,at=a,role=r) for (r,t),a in zip(n['lines'],cue['at'])]
    x=(-1 if num%2 else 1)*(3 if num in [1,10,11] else 9)
    z=[65,64,65,65,65,75][act-1]+(3 if len(n['roles'])==3 else 0)
    cam=dict(eye=[x,12 if act!=6 else 15,z],target=[0,8.2 if act in [3,5] else 7.7,2])
    return dict(sceneId=code,name=n['ending'] or str(num)+' • '+place+' / '+n['lines'][0][1].split('،')[0][:22],
        act=act,location=place,decision=num,ending=n['ending'],theme=(act-1)%3,world=world,spatial=True,
        classic=True,castScale=100,rig=2 if n['ending'] and code!='orbit' else 1 if code=='orbit' else [0,2,2,2,2,0][act-1],camera=cam,param=[52,21,35,50,77,60][act-1],
        lighting={'power':110,'gel':['#ffdfab','#ffcc9a','#b6f9ff','#a4dffa','#e0d9ff','#ffe290'][act-1]},
        furniture=[{}, {}, {}, {}, {'hidden':True},{'hidden':False,'x':76,'y':80,'size':43},{'hidden':False,'x':21,'y':79,'size':40}] if act==6 else [],
        cast=[make_actor(role,n,i) for i,role in enumerate(n['roles'])],
        choices=n['options'],winFx=['bell' if o[1] else 'click' for o in n['options']],failFx=['low' for o in n['options']],
        x=.5,y=.8,size=.4,motion=0,hide=True,bg='',hero='',scoreName='النغمات',soundName=code+'.mp3',
        text=' '.join(l['text'] for l in lines),lines=lines,voiceLang='ar',sound=data(W/(code+'.mp3')),
        syncAudio=True,soundSeconds=cue['length'],lipEnvelope=cue['lip'])
project=dict(name='آخر رنّة',schemaVersion=3,chimeEdition=1,scenes=list(map(make,nodes)))
# A standard portable file with each media asset included once.
def digest(value):return hashlib.sha256(value.encode()).hexdigest()
def package():
    obj=json.loads(dump(project))
    files={};manifest=[]
    for scene in obj['scenes']:
        for row,field in [(scene,'sound')]+[(a,'src') for a in scene['cast']]:
            val=row[field]
            sha=digest(val);path='media/'+sha
            if path not in files:manifest.append(dict(path=path,sha256=sha))
            files[path]=val
            row[field]={'file':path}
    # JSON.stringify serializes integral floats as integers.
    def canon(x):
        if isinstance(x,dict):return {k:canon(v) for k,v in x.items()}
        if isinstance(x,list):return [canon(v) for v in x]
        if isinstance(x,float) and x.is_integer():return int(x)
        return x
    obj=canon(obj)
    write('LastChime.lantern',dump(dict(format='LanternBundle',version=1,project=obj,checksum=digest(dump(obj)),manifest=manifest,files=files)))
package()
s=Path('../Studio.html').read_text()
def patch(before,after):
    global s
    assert s.count(before)==1,before[:100]
    s=s.replace(before,after)
start=s.index('<script id="stageEngine">')+len('<script id="stageEngine">')
end=s.index('</script>',start)
license=Path('../stage/THREE-LICENSE.txt').read_text()
s=s[:start]+'/*! three.js\n'+license+'*/\n'+re.sub(r'[ \t]+$','',(W/'engine.js').read_text(),flags=re.M)+s[end:]
patch("key='lantern1'","key='lantern-chime-1'")
patch("'lantern-recovery'","'lantern-chime-recovery'")
patch("   const old=localStorage.getItem(key)","   const old=(()=>{try{return localStorage.getItem(key)}catch{return null}})()||$('starterChime').textContent")
patch('<script type="application/json" id="payload">null','<!--author--><script id="starterChime" type="application/json">'+dump(project)+'</script><!--/author--><script type="application/json" id="payload">null')
patch('renderId++;stop();draw();scheduleScene()','renderId++;stop();draw();scheduleScene(); chimeDraw()')
patch("function ringDecision(kind){","function ringDecision(kind){if(fixed&&project.chimeEdition&&chimeMuted)return;")
patch('track.volume=(sceneNow.voiceVolume??100)/100','track.volume=(sceneNow.voiceVolume??100)/100; if(fixed&&project.chimeEdition)track.muted=chimeMuted')
patch("if(brokenPage){\n protectLocal=true",Path('play.js').read_text().replace('/*CAST*/null',dump(people)).replace('/*COVER*/null',dump(cards['cover']))+'\nif(brokenPage){\n protectLocal=true')
patch('<article><div id="sky">','<article>'+Path('screen.html').read_text()+'<div id="sky">')
patch('</style>\n<header','\n'+Path('play.css').read_text()+'\n</style>\n<header')
write('Studio-Chime.html',s)
player=audience_source(s)
assert 'id="starterChime"' not in player
write('index.html',player.replace('id="payload">null','id="payload">'+dump(project)))
print('Built Last Chime',len(project['scenes']),'cues')
# Explicit allowlist for the downloadable offline copy.
from zipfile import ZipFile,ZIP_DEFLATED
names=['index.html','Studio-Chime.html','LastChime.lantern','README.md','Workshop.png']
with ZipFile('LastChime.zip','w',compression=ZIP_DEFLATED,compresslevel=8) as z:
    for f in names:z.write(f)
with ZipFile('LastChime.zip') as z:
    assert z.testzip() is None
    assert z.namelist()==names and all(z.read(f)==Path(f).read_bytes() for f in names)
