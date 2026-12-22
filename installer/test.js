// SPDX-License-Identifier: GPL-3.0-or-later
import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {md5} from 'hash-wasm'
import {install,checkDevice,verifyImage,backup} from './flash.js'
import {meshcore,native} from './catalog.js'

const catalog=JSON.parse(readFileSync('dist/catalog.json'))
const file=catalog.native.pager
const data=new Uint8Array(readFileSync('dist/'+file.url))

function radio() {
  const memory=data.slice()
  return {
    memory, chip:{CHIP_NAME:'ESP32-S3'}, IS_STUB:true, writes:[],
    detectFlashSize:async()=> '16MB',
    readFlash:async(a,n)=>memory.slice(a,a+n),
    flashMd5sum:async(a,n)=>md5(memory.slice(a,a+n)),
    writeFlash(opts){this.writes.push(opts)}
  }
}
test('catalog has all boards and distinct release images',async()=>{
  assert.equal(native.length,6)
  assert.equal(meshcore.length,28)
  for (const [id] of native) {
    const f=catalog.native[id]
    await verifyImage(f,new Uint8Array(readFileSync('dist/'+f.url)))
  }
  for(const tag of ['beta_112','beta_113']){
    for(const [id] of meshcore){
      if(id==='attaky-v19'&&tag==='beta_112')continue
      const image=catalog[tag][id]
      assert.ok(image.url.endsWith('/'+tag+'/wadamesh-'+id+'-merged.bin'))
      assert.match(image.sha,/^[a-f0-9]{64}$/)
    }
  }
})
test('incompatible flash and chips, corrupt images, unexpected modes never write',async()=>{
  const dev=radio()
  for(const size of [undefined,'8MB','32MB'])assert.throws(()=>checkDevice(dev,file,size))
  dev.chip.CHIP_NAME='ESP32-P4'
  await assert.rejects(install(dev,file,data,'clean'))
  dev.chip.CHIP_NAME='ESP32-S3'
  await assert.rejects(install(dev,file,data,'wrong'))
  const broken=data.slice()
  broken[120000]^=1
  await assert.rejects(install(dev,file,broken,'clean'))
  assert.equal(dev.writes.length,0)
})
test('app-only upgrade matches layout and OTA state, never erases NVS',async()=>{
  const dev=radio()
  for(const i of [0x8000,0xe000,0xf000]){
    dev.memory[i]^=1
    await assert.rejects(install(dev,file,data,'update'))
    dev.memory[i]^=1
  }
  assert.equal(dev.writes.length,0)
  await install(dev,file,data,'update')
  assert.equal(dev.writes[0].eraseAll,false)
  assert.equal(dev.writes[0].fileArray[0].address,65536)
  assert.deepEqual(dev.writes[0].fileArray[0].data,data.slice(65536))
})
test('only clean mode requests full erase, write checksum covers the exact image',async()=>{
  const dev=radio()
  for(const mode of ['clean','factory']){
    await install(dev,file,data,mode)
    const op=dev.writes.pop()
    assert.equal(op.eraseAll,mode==='clean')
    assert.equal(op.fileArray[0].address,0)
    assert.equal(op.calculateMD5Hash(),await md5(data))
  }
})
test('full backup checks every block before offering a download',async()=>{
  const dev=radio()
  assert.deepEqual(await backup(dev,1,()=>{}),data.slice(0,1048576))
  dev.flashMd5sum=async()=>'bad'
  await assert.rejects(backup(dev,1,()=>{}))
  assert.equal(dev.writes.length,0)
})
