import {test,expect} from '@playwright/test'
const sessionToken='fixture_'+'a'.repeat(32)
test('real local Rust audit from Studio',async({page})=>{
  test.skip(process.env.STUDIO_BRIDGE_TEST!=='1','requires built local Rust binary')
  await page.goto('http://127.0.0.1:4174')
  await page.getByLabel('Switch language').click()
  await page.getByTestId('local-toggle').click()
  await page.getByTestId('local-session').fill(sessionToken)
  await page.getByTestId('local-file').setInputFiles({name:'input.txt',mimeType:'text/plain',buffer:Buffer.from('علي-private')})
  await page.getByTestId('local-run').click()
  await expect(page.getByTestId('local-result')).toContainText('Total findings: 1')
  await expect(page.getByTestId('local-result')).toContainText('unicode.arabic-letter')
  await expect(page.getByTestId('local-result')).not.toContainText('private')
})

test('remote origin cannot select or send source files',async({page})=>{
  const html=await (await page.request.get('http://127.0.0.1:4173')).text()
  await page.route('http://remote.test/**',async route=>{
    const path=new URL(route.request().url()).pathname
    if(path==='/')return route.fulfill({contentType:'text/html',body:html})
    const asset=await page.request.get('http://127.0.0.1:4173'+path)
    return route.fulfill({response:asset})
  })
  await page.goto('http://remote.test/')
  await page.getByTestId('local-toggle').click()
  await expect(page.getByTestId('local-file')).toHaveCount(0)
  await expect(page.getByRole('alert')).toContainText('127.0.0.1')
})


test('typed CSV audit applies explicit Rule Builder policy',async({page})=>{
  test.skip(process.env.STUDIO_BRIDGE_TEST!=='1','requires built local Rust binary')
  await page.goto('http://127.0.0.1:4174')
  await page.getByLabel('Switch language').click()
  await page.getByTestId('rules-toggle').click()
  await page.getByTestId('rule-kind-0').selectOption('toman')
  await page.getByTestId('apply-rules').click()
  await expect(page.getByTestId('local-mode')).toHaveValue('typed-csv')
  await expect(page.getByTestId('active-schema')).toHaveText('toman')
  await page.getByTestId('local-session').fill(sessionToken)
  await page.getByTestId('local-file').setInputFiles({name:'amount.csv',mimeType:'text/csv',buffer:Buffer.from('1.25\n')})
  await page.getByTestId('local-run').click()
  await expect(page.getByTestId('local-result')).toContainText('schema.money')
  await expect(page.getByTestId('local-result')).not.toContainText('1.25')
})
test('unavailable bridge never receives a source POST',async({page})=>{
  let posted=false
  await page.route('**/api/audit/**',async route=>{posted=true;await route.abort()})
  await page.goto('/')
  await page.getByTestId('local-toggle').click()
  await page.getByTestId('local-session').fill(sessionToken)
  await page.getByTestId('local-file').setInputFiles({name:'private.txt',mimeType:'text/plain',buffer:Buffer.from('private')})
  await page.getByTestId('local-run').click()
  await expect(page.getByRole('alert')).toBeVisible()
  expect(posted).toBe(false)
})


test('wrong local session token never sends source',async({page})=>{
  test.skip(process.env.STUDIO_BRIDGE_TEST!=='1','requires local bridge')
  let posted=false
  await page.route('**/api/audit/**',async route=>{posted=true;await route.abort()})
  await page.goto('http://127.0.0.1:4174')
  await page.getByTestId('local-toggle').click()
  await page.getByTestId('local-session').fill('x'.repeat(32))
  await page.getByTestId('local-file').setInputFiles({name:'private.txt',mimeType:'text/plain',buffer:Buffer.from('private')})
  await page.getByTestId('local-run').click()
  await expect(page.getByRole('alert')).toBeVisible()
  expect(posted).toBe(false)
  await page.getByTestId('local-toggle').click()
  await page.getByTestId('local-toggle').click()
  await expect(page.getByTestId('local-session')).toHaveValue('')
})
