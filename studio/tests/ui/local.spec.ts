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


test('SQL source manager selects configured profile and eligible column',async({page})=>{
  const calls:string[]=[]
  await page.route('**/api/sources',async route=>{
    const body=route.request().postDataJSON()
    calls.push(body.operation)
    expect(route.request().headers()['x-farsiintegrity-session']).toBe(sessionToken)
    const base={schema_version:1,read_only:true,operation:body.operation}
    const result=body.operation==='list'?{profiles:[{id:1,engine:'postgres'}]}:
      body.operation==='discover'?{tables:[{schema_version:1,table:1,name:'customers',columns:2}]}:
      body.operation==='columns'?{columns:[{schema_version:1,column:1,name:'id',auditable:false},{schema_version:1,column:2,name:'name',auditable:true}]}:
      {exit:1,report:'{"schema_version":1,"record":1,"column":1,"byte_offset":4,"code":"unicode.arabic-letter"}\n'}
    if(body.operation==='audit')expect(body).toEqual({operation:'audit',profile:1,table:'customers',column:'name'})
    await route.fulfill({json:{...base,...result},headers:{'X-FarsiIntegrity-Bridge':'1'}})
  })
  await page.goto('/')
  await page.getByLabel('Switch language').click()
  await page.getByTestId('local-toggle').click()
  await page.getByTestId('local-session').fill(sessionToken)
  await page.getByTestId('sources-toggle').click()
  await page.getByTestId('sources-list').click()
  await page.getByTestId('sources-profile').selectOption('1')
  await page.getByTestId('sources-discover').click()
  await page.getByTestId('sources-table').selectOption('customers')
  await page.getByTestId('sources-columns').click()
  await expect(page.getByTestId('sources-column').locator('option[value="id"]')).toBeDisabled()
  await page.getByTestId('sources-column').selectOption('name')
  await page.getByTestId('sources-audit').click()
  await expect(page.getByTestId('sources-result')).toContainText('Total findings: 1')
  await expect(page.getByTestId('sources-result')).toContainText('unicode.arabic-letter')
  expect(calls).toEqual(['list','discover','columns','audit'])
})
