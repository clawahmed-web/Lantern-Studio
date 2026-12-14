// Use the same aspect ratio at every level. Never resize the CSS viewport.
const levels=[[720,384],[960,512],[1200,640],[1440,768]]
export function quality(renderer){
 let mode='auto',level=levels.length-1,previous=null,slow=0,fast=0
 renderer.setSize(...levels[level],false)
 function reset(){
  previous=null
  fast=slow=0
 }
 function resize(next){
  reset()
  if(next===level)return false
  level=next
  renderer.setSize(...levels[level],false)
  return true
 }
 function select(value){
  if(!['auto','high','eco'].includes(value))return false
  mode=value
  return resize(mode==='eco'?0:levels.length-1)
 }
 function sample(now){
  if(mode!=='auto')return
  const dt=now-previous
  if(previous===null||dt<=0||dt>300)reset()
  else{
   slow=dt>1000/24?slow+1:0
   fast=dt<25?fast+1:0
   if(slow>=10&&level>0)resize(level-1)
   else if(fast>=45&&level<levels.length-1)resize(level+1)
  }
  previous=now
 }
 return {sample,select,reset}
}
