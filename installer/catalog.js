// SPDX-License-Identifier: GPL-3.0-or-later
export const native = [
  ['t-deck','T-Deck / Plus','LilyGo','deck','SX1262 · Plus unverified'],
  ['pager','T-LoRa Pager','LilyGo','pager','LR1121 or SX1262 · wheel'],
  ['m9','ThinkNode M9','Elecrow','m9','LR1110 · keyboard'],
  ['heltec-v4','V4 + TFT','Heltec','v4','CHSC6x touchscreen'],
  ['heltec-r8','V4-R8','Heltec','r8','Expansion Kit V2'],
  ['rak-tap-v2','WisMesh Tap V2','RAK','tap','RAK3312 · 16 MB']
]
const variants = [
  ...native.filter(b=>b[0]!=='pager').map(([id,name,brand,style,desc])=>
    [({'t-deck':'tdeck',m9:'thinknode-m9','heltec-v4':'heltec-v4-tft','heltec-r8':'heltec-v4-r8-tft'})[id]||id,name,brand,style,id==='t-deck'?'SX1262':desc]),
  ...['LR1121','SX1262'].map(r=>['tlora-pager-'+r.toLowerCase(),'T-LoRa Pager','LilyGo','pager',r]),
  ...['1.0','1.1'].map(r=>['tdeck-pro-v'+r.replace('.','-'),'T-Deck Pro','LilyGo','m9','PCB V'+r]),
  ['tdeck-max','T-Deck Max','LilyGo','m9','E-paper'],
  ['attaky','Mesh Series','Attaky','tap','Original · excludes v1.9'],
  ['attaky-v19','Mesh Deck Pager','Attaky','deck','1W 6X v1.9 only'],
  ['sensecap-indicator','SenseCAP Indicator','Seeed','square','D1L · 8 MB'],
  ['wio-tracker-l2','Wio Tracker L2','Seeed','tap','SX1262'],
  ['twatch-s3','T-Watch S3','LilyGo','watch','S3 only'],
  ['crowpanel-35','CrowPanel 3.5″','Elecrow','tap','Advance · SX1262'],
  ['crowpanel-50','CrowPanel 5″','Elecrow','tap','Advance V1.1+ · SX1262'],
  ...['1.0','1.1','1.2'].map(r=>['crowpanel-p4-101-v'+r.replace('.',''),'CrowPanel 10.1″','Elecrow','tap','Advanced V'+r+' · SX1262'])
]
for (const lcd of [false,true]) for (const lr of [false,true]) for (const at of [false,true]) {
  variants.push(['tdisplay-p4'+(lcd?'-lcd':'')+(lr?'-lr2021':'')+(at?'-at':''),
    'T-Display P4','LilyGo','v4',[lcd?'LCD':'AMOLED',lr?'LR2021':'SX1262',at?'Legacy AT':'Hosted'].join(' · ')])
}
export const meshcore=variants
