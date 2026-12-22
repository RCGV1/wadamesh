// SPDX-License-Identifier: GPL-3.0-or-later
import {md5} from 'hash-wasm'

export async function verifyImage(file, data) {
  const offset=file.chip===18 ? 8192 : 0
  if(data.length!==file.bytes || data[offset]!==233 || data[offset+12]!==file.chip ||
     data.length>file.mb*1048576 || (1<<(data[offset+3]>>4))!==file.mb)
    throw Error('Unexpected firmware size or chip header. No write started.')
  const digest=await crypto.subtle.digest('SHA-256',data)
  const hex=Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,'0')).join('')
  if(hex!==file.sha) throw Error('Firmware checksum failed. Reload and try again.')
}

export function checkDevice(loader, file, size) {
  const chip=file.chip===18?'ESP32-P4':'ESP32-S3'
  if(loader.chip.CHIP_NAME!==chip || size!==file.mb+'MB')
    throw Error('Expected '+chip+' with '+file.mb+' MB. Detected '+loader.chip.CHIP_NAME+' with '+(size||'unknown flash')+'. Check your selection.')
  if(!loader.IS_STUB || loader.secureDownloadMode) throw Error('Standard flash access is unavailable. No data written.')
}

async function readVerified(loader,start,length) {
  const bytes=await loader.readFlash(start,length)
  if(bytes.length!==length || await md5(bytes)!==await loader.flashMd5sum(start,length))
    throw Error('Could not verify flash read. Reconnect and try again.')
  return bytes
}

// An app-only update is safe only when the factory boot selection and partition
// layout match. Never guess the running slot on a radio that has received OTA.
export async function updatePart(loader,data) {
  const table=await readVerified(loader,0x8000,0x8000)
  const same=(start,end)=>table.subarray(start-0x8000,end-0x8000).every((v,i)=>v===data[start+i])
  if(!same(0x8000,0x9000)||!same(0xe000,0x10000))
    throw Error('Partition layout or boot slot differs. Back up and choose a clean install.')
  const view=new DataView(data.buffer,data.byteOffset,data.byteLength)
  let app=false,ota=false
  for(let i=0x8000;view.getUint16(i,true)===0x50aa;i+=32) {
    const offset=view.getUint32(i+4,true), length=view.getUint32(i+8,true)
    if(data[i+2]===0&&data[i+3]===16&&offset===65536&&data.length<=offset+length) app=true
    if(data[i+2]===1&&data[i+3]===0&&offset===0xe000&&length===8192) ota=true
  }
  if(!app||!ota||data[65536]!==233||view.getUint32(0xe000,true)!==1)
    throw Error('App-only updates are unavailable for this layout.')
  return {address:65536,data:data.slice(65536)}
}

export async function backup(loader,mb,progress) {
  const bytes=new Uint8Array(mb*1048576)
  const block=256*1024
  for(let start=0;start<bytes.length;start+=block) {
    bytes.set(await readVerified(loader,start,block),start)
    progress((start+block)/bytes.length)
  }
  return bytes
}

export async function install(loader,file,data,mode,progress) {
  if(!['update','factory','clean'].includes(mode)) throw Error('Select an installation mode.')
  await verifyImage(file,data)
  checkDevice(loader,file,await loader.detectFlashSize())
  const part=mode==='update'?await updatePart(loader,data):{address:0,data}
  const expected=await md5(part.data)
  await loader.writeFlash({
    fileArray:[part], flashMode:'keep', flashSize:'keep', flashFreq:'keep',
    eraseAll:mode==='clean', compress:true,
    reportProgress:(_,written,total)=>progress(written/total),
    calculateMD5Hash:()=>expected
  })
}
