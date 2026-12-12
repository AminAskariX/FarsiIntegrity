import {test, expect, type Page} from '@playwright/test'

const origin='http://tauri.localhost'
const report=JSON.stringify({schema_version:1,code:'unicode.arabic-letter',line:1,byte_offset:0})+'\n'

// Emulate only the native frontend environment, not the operating-system IPC.
async function mockNative(page:Page){
  await page.route(origin+'/**',async route=>{
    const url=new URL(route.request().url())
    const response=await route.fetch({url:'http://127.0.0.1:4173'+url.pathname+url.search})
    await route.fulfill({response})
  })
  await page.addInitScript(({report})=>{
    const w=window as any
    w.nativeCalls=[]
    w.nativeResponse={exit:1,report}
    w.__TAURI__={core:{invoke:async(command:string,args:unknown)=>{
      w.nativeCalls.push({command,args})
      if(w.nativePending)await new Promise<void>(resolve=>{w.finishNative=resolve})
      return w.nativeResponse
    }}}
  },{report})
  await page.goto(origin)
}
async function choose(page:Page,bytes:Buffer){
  await page.getByTestId('native-file').setInputFiles({name:'input.txt',mimeType:'text/plain',buffer:bytes})
}
test('native read-only audit sends explicit UTF-8 bytes and validates private report',async({page})=>{
  await mockNative(page)
  await page.getByTestId('native-toggle').click()
  await choose(page,Buffer.from('ك'))
  await page.getByTestId('native-run').click()
  await expect(page.getByTestId('native-result')).toContainText('unicode.arabic-letter')
  expect(await page.evaluate(()=>(window as any).nativeCalls)).toEqual([
    {command:'native_audit',args:{mode:'text',source:'ك',schema:null}}
  ])
  await page.evaluate(()=>{(window as any).nativeResponse={exit:1,report:'{"raw":"secret"}'}})
  await page.getByTestId('native-run').click()
  await expect(page.getByTestId('native-result')).toHaveCount(0)
  await expect(page.getByRole('alert')).toBeVisible()
  await expect(page.locator('body')).not.toContainText('secret')
})
test('native rejects oversize and malformed UTF-8 before invoke',async({page})=>{
  await mockNative(page)
  await page.getByTestId('native-toggle').click()
  for(const bytes of [Buffer.alloc(65537,65),Buffer.from([0xc3,0x28])]){
    await choose(page,bytes)
    await page.getByTestId('native-run').click()
    await expect(page.getByRole('alert')).toBeVisible()
    await expect(page.getByTestId('native-result')).toHaveCount(0)
  }
  expect(await page.evaluate(()=>(window as any).nativeCalls)).toEqual([])
})
test('closing a native session discards late results',async({page})=>{
  await mockNative(page)
  await page.evaluate(()=>{(window as any).nativePending=true})
  await page.getByTestId('native-toggle').click()
  await choose(page,Buffer.from('ك'))
  await page.getByTestId('native-run').click()
  await expect.poll(()=>page.evaluate(()=>typeof (window as any).finishNative)).toBe('function')
  await page.getByTestId('native-toggle').click()
  await page.evaluate(()=>{(window as any).finishNative()})
  await page.getByTestId('native-toggle').click()
  await expect(page.getByTestId('native-result')).toHaveCount(0)
  await expect(page.getByTestId('native-run')).toBeDisabled()
})
test('ordinary web origin does not trust a spoofed Tauri global',async({page})=>{
  await page.addInitScript(()=>{(window as any).__TAURI__={core:{invoke:()=>Promise.reject(new Error('unexpected'))}}})
  await page.goto('/')
  await expect(page.getByTestId('native-toggle')).toHaveCount(0)
})
