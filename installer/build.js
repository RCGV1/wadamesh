// SPDX-License-Identifier: GPL-3.0-or-later
import {build} from 'esbuild'
import {readFileSync as read,writeFileSync as write,copyFileSync as copy,cpSync,mkdirSync,rmSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {native,meshcore} from './catalog.js'
const json=f=>JSON.parse(read(f))
const catalog=json('meshcore.json')
for(const release of Object.values(catalog)) {
  if(Object.keys(release).some(k=>!meshcore.some(b=>b[0]===k))) throw Error('Unknown board')
}
if(meshcore.some(([id])=>!catalog.beta_113[id])) throw Error('Incomplete MeshCore catalog')
const dest='dist/'
rmSync(dest,{recursive:true,force:true})
mkdirSync(dest+'firmware',{recursive:true})
catalog.native={}
for (const [id] of native) {
  const dir='../out/meshtastic/'+id+'/'
  const info=json(dir+'build-info.json')
  const data=read(dir+'firmware-wadamesh-'+id+'.factory.bin')
  const hash=b=>createHash('sha256').update(b).digest('hex')
  const sha=hash(data)
  if(info.board!==id || info.artifacts[info.factory_source]!==sha ||
     info.artifacts[info.factory_source.replace('.factory.bin','.bin')]!==hash(data.subarray(65536)) ||
     data[12]!==9 || data[65536]!==233) throw Error('Image mismatch '+id)
  const url='firmware/'+id+'-'+sha.slice(0,12)+'.bin'
  write(dest+url,data)
  write(dest+'firmware/'+id+'.json',JSON.stringify(info,null,2))
  catalog.native[id]={url,sha,bytes:data.length,mb:16,chip:9}
}
write(dest+'catalog.json',JSON.stringify(catalog))
for(const name of ['index.html','style.css','../NOTICE','../LICENSE']) copy(name,dest+name.split('/').pop())
cpSync('screens',dest+'screens',{recursive:true})
write(dest+'.nojekyll','')
write(dest+'third-party.txt',['esptool-js','hash-wasm','pako','atob-lite'].map(n=>n+'\n'+read('node_modules/'+n+(n==='atob-lite'?'/LICENSE.md':'/LICENSE'),'utf8')).join('\n\n'))
await build({entryPoints:['app.js'],bundle:true,outfile:dest+'app.js',format:'esm',minify:true})
