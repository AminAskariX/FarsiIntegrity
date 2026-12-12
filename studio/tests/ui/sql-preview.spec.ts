import {test,expect} from '@playwright/test'

test('SQL preview is private, policy-bound and clears on selection change',async({page})=>{
  const calls:Record<string,unknown>[]=[]
  let malformed=false
  await page.route('**/api/sources',async route=>{
    const body=route.request().postDataJSON()
    calls.push(body)
    const base={schema_version:1,read_only:true,operation:body.operation}
    let data:unknown
    switch(body.operation){
      case 'list': data={...base,profiles:[{id:1,engine:'postgres'}]};break
      case 'discover': data={...base,tables:[{schema_version:1,table:1,name:'customers',columns:2}]};break
      case 'columns': data={...base,columns:[{schema_version:1,column:2,name:'name',auditable:true}]};break
      case 'preview': data={...base,summary:{schema_version:1,kind:'sql_normalization_preview',read_only:true,digits:body.digits,scanned:3,text_rows:2,changed:malformed?4:1,collision_groups:0}};break
      default: throw new Error('unexpected operation')
    }
    await route.fulfill({json:data,headers:{'X-FarsiIntegrity-Bridge':'1'}})
  })
  await page.goto('/')
  await page.getByTestId('local-toggle').click()
  await page.getByTestId('local-session').fill('fixture_'+'a'.repeat(32))
  await page.getByTestId('sources-toggle').click()
  await page.getByTestId('sources-list').click()
  await page.getByTestId('sources-profile').selectOption('1')
  await page.getByTestId('sources-discover').click()
  await page.getByTestId('sources-table').selectOption('customers')
  await page.getByTestId('sources-columns').click()
  await page.getByTestId('sources-column').selectOption('name')
  await page.getByTestId('sources-digits').selectOption('persian')
  await page.getByTestId('sources-preview').click()
  await expect(page.getByTestId('sources-preview-changed')).toHaveText('1')
  expect(calls.at(-1)).toEqual({operation:'preview',profile:1,table:'customers',column:'name',digits:'persian'})
  await page.getByTestId('sources-digits').selectOption('ascii')
  await expect(page.getByTestId('sources-preview-result')).toHaveCount(0)
  malformed=true
  await page.getByTestId('sources-preview').click()
  await expect(page.getByRole('alert')).toBeVisible()
  await expect(page.getByTestId('sources-preview-result')).toHaveCount(0)
  await page.getByTestId('sources-toggle').click()
  await expect(page.getByTestId('sources-preview-result')).toHaveCount(0)
})
