// SPDX-License-Identifier: GPL-3.0-or-later
// Test the built site at a synthetic HTTPS origin without a live serial port.
import {chromium} from 'playwright-core'
import {resolve} from 'node:path'
import assert from 'node:assert/strict'
const browser=await chromium.launch({executablePath:process.env.CHROME})
try{
 const page=await browser.newPage({viewport:{width:1280,height:940}})
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 await page.route('https://test.invalid/wadamesh/**',route=>{
   const path=new URL(route.request().url()).pathname.slice('/wadamesh/'.length)
   return route.fulfill({path:resolve('dist',path||'index.html')})
 })
 await page.addInitScript(()=>Object.defineProperty(navigator,'serial',{value:{requestPort:async()=>{throw new DOMException('cancel','NotFoundError')}}}))
 await page.goto('https://test.invalid/wadamesh/')
 const cards=page.locator('#boards button')
 await cards.first().waitFor({timeout:5000})
 assert.equal(await cards.count(),6)
 await page.fill('#filter','TPager')
 assert.equal(await cards.count(),1)
 await page.fill('#filter','')
 await cards.nth(1).click()
 if(process.env.SHOT)await page.screenshot({path:process.env.SHOT})
 await page.click('#connect')
 await page.waitForFunction(()=>document.querySelector('#status').textContent==='No port selected.')
 assert.equal(await page.locator('#flash').isVisible(),false)
 await page.click('#preview')
 await page.getByRole('button',{name:'Settings',exact:true}).click()
 await page.getByRole('button',{name:'LoRa',exact:true}).click()
 await page.keyboard.press('Escape')
 await page.click('#core')
 assert.equal(await cards.count(),27)
 await page.selectOption('#release','beta_113')
 assert.equal(await cards.count(),28)
 await page.fill('#filter','1W 6X')
 assert.equal(await cards.count(),1)
 await cards.first().click()
 assert.match(await page.getAttribute('#binary','href'),/attaky-v19-merged.bin/)
 await page.setViewportSize({width:375,height:750})
 await page.click('#native')
 await cards.first().click()
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 assert.deepEqual(errors,[])
 console.log('Browser smoke passed')
}finally{await browser.close()}
