const fs=require('fs')
const built=require('esbuild').buildSync({entryPoints:[__dirname+'/stage.js'],minify:true,bundle:true,write:false})
const path=__dirname+'/../Studio.html'
const script=built.outputFiles[0].text.replace(/[ \t]+$/gm,'')
const page=fs.readFileSync(path,'utf8')
const marker=/<script id="stageEngine">[\s\S]*?<\/script>/
if(!marker.test(page)) throw Error('missing stageEngine')
fs.writeFileSync(path,page.replace(marker,()=>'<script id="stageEngine">'+script+'</script>'))
