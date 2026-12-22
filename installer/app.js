// SPDX-License-Identifier: GPL-3.0-or-later
import {Transport,ESPLoader} from 'esptool-js'
import {native,meshcore} from './catalog.js'
import {checkDevice,backup,install,verifyImage} from './flash.js'

const $=id=>document.getElementById(id)
const bar=document.querySelector('progress')
const setStatus=text=>$('status').textContent=text
const serial=!!navigator.serial && isSecureContext
let catalog, selected, file, transport, loader, busy=false
const isNative=()=>$('release').value==='native'
const channels=()=>catalog[$('release').value]
const img={
  deck:[92,83,45,10],pager:[128,73,41,12],m9:[69,97,47,9],
  tap:[109,76,60,0],v4:[64,96,78,0],r8:[70,97,74,0],square:[81,81,66,0],watch:[65,65,50,0]
}
function drawing(style){
  const [w,h,s,n]=img[style]
  const rows=n?Array.from({length:4},(_,j)=>Array.from({length:n},(_,i)=>
    `<rect x="${7+i*(w-14)/n}" y="${s+11+j*(h-s-14)/4}" width="${(w-14)/n-1.6}" height="${(h-s-14)/4-1.6}" rx="1.4" fill="#758784"/>`).join('')).join(''):''
  return `<svg aria-hidden="true" viewBox="0 0 170 120"><g transform="translate(${(170-w)/2},${(120-h)/2+4})">
    ${style==='watch'?'<rect x="14" y="-20" width="37" height="105" rx="5" fill="#495958"/>':
    '<rect x="10" y="-10" width="7" height="15" rx="2" fill="#627571"/>'}
    <rect x="1" y="3" width="${w}" height="${h}" rx="8" fill="#0a1010" stroke="#53615f"/>
    <rect width="${w}" height="${h}" rx="8" fill="#283634" stroke="#80918e"/>
    <rect x="5" y="5" width="${w-10}" height="${s+2}" rx="3" fill="#060d0d"/>
    <image href="screens/${style==='pager'?'settings':'home'}.png" x="7" y="7" width="${w-14}" height="${s-2}" preserveAspectRatio="xMidYMid slice"/>
    ${rows||`<circle cx="${w/2}" cy="${h-5}" r="2" fill="#abed89"/>`}
    ${style==='pager'?'<rect x="128" y="10" width="6" height="19" rx="2" fill="#b2c4bd"/>':''}
    </g></svg>`
}
function reset(){
  selected=file=null
  $('model').textContent='Select a device'
  $('detail').textContent='Match the display, radio module and hardware revision to the label on your device.'
  $('options').hidden=$('binary').hidden=true
  $('connect').disabled=true
  setStatus(serial?'':'USB flashing requires desktop Chrome or Edge over HTTPS. You can still download an image.')
}
function render(){
  const query=$('filter').value.toLowerCase().trim().split(/\s+/)
  const normalize=text=>text.toLowerCase().replace(/[^a-z0-9]/g,'')
  const boards=(isNative()?native:meshcore).filter(board=>{
    const aliases=board[3]==='pager'?' t-pager tpager':''
    const terms=normalize(board.join(' ')+aliases)
    return channels()[board[0]]&&query.every(q=>terms.includes(normalize(q)))
  })
  $('boards').replaceChildren()
  $('count').textContent=boards.length+' devices'
  $('other').hidden=isNative()
  for(const board of boards){
    const [id,name,brand,style,desc]=board
    const btn=document.createElement('button')
    btn.innerHTML=drawing(style)+`<small>${brand}</small><b>${name}</b><span>${desc}</span>`
    btn.setAttribute('aria-pressed',String(selected===board))
    btn.disabled=!!transport||busy
    btn.onclick=()=>{
      selected=board
      file=channels()[id]
      $('model').textContent=name
      $('detail').textContent=[brand,desc,file.chip===18?'ESP32-P4':'ESP32-S3',file.mb+' MB',isNative()?'Meshtastic · experimental':'MeshCore · '+$('release').value].join(' · ')
      $('options').hidden=$('binary').hidden=false
      $('binary').href=file.url
      $('connect').disabled=!serial
      $('mode').value='factory'
      $('mode').querySelector('[value=update]').disabled=file.chip!==9
      modeChanged()
      for(const other of $('boards').children)other.setAttribute('aria-pressed',String(other===btn))
      if(matchMedia('(max-width: 800px)').matches)document.querySelector('aside').scrollIntoView({behavior:'smooth'})
    }
    $('boards').append(btn)
  }
  if(!boards.length)$('boards').textContent=isNative()
    ? 'No native match. Select MeshCore to see upstream builds for that network.'
    : 'No matching board. Try the beta channel or check the hardware revision.'
}
function network(nativeMode){
  $('native').setAttribute('aria-pressed',String(nativeMode))
  $('core').setAttribute('aria-pressed',String(!nativeMode))
  $('release').replaceChildren(...(nativeMode?[new Option('Experimental','native')]:[new Option('Stable · 112','beta_112'),new Option('Beta · 113','beta_113')]))
  $('filter').value=''
  reset();render()
}
function modeChanged(){
  $('agree').checked=false
  $('flash').disabled=true
  const mode=$('mode').value
  $('warning').textContent={
    clean:'Erases the entire flash, including messages, identity and settings. Use when switching networks or layouts.',
    factory:'Overwrites the bootloader, partitions, settings and firmware. Back up first. Use Clean install when switching networks.',
    update:'Only for the same board and network. Checks the partition table and boot slot first. Back up before updating.'
  }[mode]
  $('confirm').textContent='I confirmed the exact board and '+(mode==='clean'?'accept full erasure.':mode==='factory'?'accept possible data loss.':'am updating the same firmware family.')
}
function lock(working){
  busy=working
  for(const el of document.querySelectorAll('section button, section input, section select'))el.disabled=working||!!transport
  for(const id of ['save','disconnect','agree','mode'])$(id).disabled=working
  $('flash').disabled=working||!$('agree').checked
  $('connect').disabled=working||!serial||!selected
  $('connect').hidden=!!loader
  $('actions').hidden=!loader
  bar.hidden=!working
  bar.value=0
}
async function close(){
  try{await transport?.disconnect()}catch{}
  transport=loader=null
  $('agree').checked=false
  lock(false)
}
function message(error){
  setStatus(error.name==='NotFoundError'?'No port selected.':error.message+' Check the USB cable, close serial monitors and try bootloader mode.')
}
$('connect').onclick=async()=>{
  lock(true)
  try{
    const port=await navigator.serial.requestPort()
    setStatus('Checking chip and flash size…')
    transport=new Transport(port)
    loader=new ESPLoader({transport,baudrate:460800})
    await loader.main()
    const size=await loader.detectFlashSize()
    checkDevice(loader,file,size)
    setStatus('Connected · '+loader.chip.CHIP_NAME+' · '+size+'. USB cannot confirm the model. Check the board label.')
    lock(false)
  }catch(e){message(e);await close()}
}
$('disconnect').onclick=async()=>{
  lock(true)
  try{await loader.after()}catch{}
  await close();setStatus('Disconnected.')
}
$('save').onclick=async()=>{
  lock(true)
  try{
    const bytes=await backup(loader,file.mb,p=>progress('Reading backup',p))
    const link=document.createElement('a')
    link.href=URL.createObjectURL(new Blob([bytes]))
    link.download='private-'+selected[0]+'-'+Date.now()+'.bin'
    link.click()
    setTimeout(()=>URL.revokeObjectURL(link.href),60000)
    setStatus('Backup verified. Check your downloads before proceeding.')
    lock(false)
  }catch(e){message(e);await close()}
}
function progress(title,p){
  bar.value=Math.round(p*100)
  setStatus(title+' · '+bar.value+'%')
}
$('flash').onclick=async()=>{
  if(!loader||!$('agree').checked||busy)return
  const mode=$('mode').value
  if(!confirm($('model').textContent+' — '+$('detail').textContent+'\n\n'+$('warning').textContent+'\n\nStart '+$('mode').selectedOptions[0].text+'?'))return
  lock(true)
  try{
    setStatus('Downloading and checking firmware…')
    const response=await fetch(file.url,{cache:'no-store',credentials:'omit'})
    if(!response.ok)throw Error('Firmware download failed. No write started.')
    const data=new Uint8Array(await response.arrayBuffer())
    await verifyImage(file,data)
    setStatus('Preparing flash. Keep the cable connected…')
    await install(loader,file,data,mode,p=>progress(p<1?'Writing firmware':'Verifying flash',p))
    try{await loader.after()}catch{}
    setStatus('Firmware verified. Press Reset if the device does not restart. Set your region before using the radio.')
  }catch(e){message(e)}finally{await close()}
}
window.addEventListener('beforeunload',e=>{if(busy){e.preventDefault();e.returnValue=true}})
$('agree').onchange=()=>$('flash').disabled=!$('agree').checked
$('mode').onchange=modeChanged
$('native').onclick=()=>network(true)
$('core').onclick=()=>network(false)
$('release').onchange=$('filter').oninput=()=>{reset();render()}
function tour(screen){
  $('screen').src='screens/'+screen+'.png'
  $('tour').replaceChildren()
  for(const [key,title] of Object.entries({home:'Home',chats:'Chats',nodes:'Contacts',settings:'Settings',...(['settings','lora'].includes(screen)?{lora:'LoRa'}:{})})){
    const button=document.createElement('button')
    button.textContent=title
    button.setAttribute('aria-pressed',String(key===screen))
    button.onclick=()=>tour(key)
    $('tour').append(button)
  }
}
$('preview').onclick=()=>{tour('home');document.querySelector('dialog').showModal()}
fetch('catalog.json',{cache:'no-store'}).then(r=>r.json()).then(data=>{catalog=data;network(true)}).catch(()=>setStatus('Could not load the firmware list. Refresh to retry.'))
