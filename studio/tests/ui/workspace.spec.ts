import { test, expect } from '@playwright/test'
test('local report import, direction switch, and clear',async({page})=>{
  const external:string[]=[]
  page.on('request',r=>{if(!r.url().startsWith('http://127.0.0.1:4173/'))external.push(r.url())})
  await page.goto('/')
  await expect(page.locator('html')).toHaveAttribute('dir','rtl')
  await page.getByLabel('Switch language').click()
  await expect(page.locator('html')).toHaveAttribute('dir','ltr')
  await page.getByTestId('exit').selectOption('1')
  await page.getByTestId('file').setInputFiles({name:'report.jsonl',mimeType:'application/json',buffer:Buffer.from('{"schema_version":1,"line":1,"byte_offset":0,"code":"unicode.arabic-letter"}\n')})
  await expect(page.getByTestId('total')).toHaveText('1')
  await expect(page.locator('tbody')).toContainText('unicode.arabic-letter')
  await page.getByRole('button',{name:'Clear session'}).click()
  await expect(page.getByText('No report loaded')).toBeVisible()
  expect(external).toEqual([])
})
test('rejects private unknown fields on mobile',async({page})=>{
  await page.setViewportSize({width:390,height:844})
  await page.goto('/')
  await page.getByLabel('Switch language').click()
  await page.getByTestId('exit').selectOption('1')
  await page.getByTestId('file').setInputFiles({name:'report.jsonl',mimeType:'application/json',buffer:Buffer.from('{"schema_version":1,"line":1,"byte_offset":0,"code":"unicode.arabic-letter","raw":"PRIVATE_TEST"}')})
  await expect(page.getByRole('alert')).toHaveText('Unsupported report structure.')
  await expect(page.locator('body')).not.toContainText('PRIVATE_TEST')
})

test('renders plan and rehearsal modes with safe summaries',async({page})=>{
  await page.goto('/')
  await page.getByLabel('Switch language').click()
  await page.getByTestId('mode').selectOption('plan')
  await page.getByTestId('exit').selectOption('1')
  await page.getByTestId('file').setInputFiles({name:'plan.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify({schema_version:1,kind:'dependency_plan',metadata_only:true,order:[1],blocked:[2],cycles:[[2]],missing_parent:[],blocked_dependents:[]}))})
  await expect(page.getByTestId('plan-order')).toContainText('Table 1')
  await expect(page.getByTestId('plan-blocked')).toContainText('Table 2')
  await page.getByTestId('mode').selectOption('simulation')
  await page.getByTestId('file').setInputFiles({name:'simulation.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify({schema_version:1,kind:'normalization_simulation',staging_only:true,scanned:5,text_rows:4,changed:1,collision_groups:0,rollback_verified:true}))})
  await expect(page.getByTestId('rollback')).toContainText('verified in report')
})


test('human decisions remain review-only and reset with session',async({page})=>{
  await page.goto('/')
  await page.getByLabel('Switch language').click()
  await page.getByTestId('mode').selectOption('candidates')
  await page.getByTestId('exit').selectOption('1')
  await page.getByTestId('file').setInputFiles({name:'candidates.jsonl',mimeType:'application/json',buffer:Buffer.from('{"schema_version":1,"column":2,"group":1,"records":[1,3]}\n')})
  await expect(page.getByTestId('review-pending')).toHaveText('1')
  await page.getByTestId('decision-1-confirmed').click()
  await expect(page.getByTestId('review-confirmed')).toHaveText('1')
  const download=page.waitForEvent('download')
  await page.getByRole('button',{name:'Download review manifest'}).click()
  expect((await download).suggestedFilename()).toBe('farsiintegrity-candidate-review.json')
  await page.getByRole('button',{name:'Clear session'}).click()
  await expect(page.getByText('No report loaded')).toBeVisible()
})


test('rule builder emits ordered typed policies without running a command',async({page})=>{
  await page.goto('/')
  await page.getByLabel('Switch language').click()
  await page.getByTestId('rules-toggle').click()
  await page.getByTestId('rule-kind-0').selectOption('id')
  await page.getByTestId('rule-add').click()
  await page.getByTestId('rule-kind-1').selectOption('toman')
  await page.getByTestId('rule-required-1').uncheck()
  await expect(page.getByTestId('rule-spec')).toHaveValue('id,toman?')
})


test('composite candidate report shows matching columns',async({page})=>{
  await page.goto('/')
  await page.getByLabel('Switch language').click()
  await page.getByTestId('mode').selectOption('candidates')
  await page.getByTestId('exit').selectOption('1')
  await page.getByTestId('file').setInputFiles({name:'composite.jsonl',mimeType:'application/json',buffer:Buffer.from('{"schema_version":1,"columns":[2,1],"group":1,"records":[1,3]}\n')})
  await expect(page.getByTestId('candidate-columns')).toHaveText('2 · 1')
})


test('Excel report displays worksheet and actual cell coordinates',async({page})=>{
  await page.goto('/')
  await page.getByLabel('Switch language').click()
  await page.getByTestId('exit').selectOption('1')
  await page.getByTestId('file').setInputFiles({name:'excel.jsonl',mimeType:'application/json',buffer:Buffer.from('{"schema_version":1,"sheet":2,"record":7,"column":4,"byte_offset":0,"code":"unicode.arabic-letter"}\n')})
  await expect(page.getByTestId('xlsx-sheet')).toHaveText('Worksheet 2')
  await expect(page.getByRole('columnheader',{name:'Excel row'})).toBeVisible()
  await expect(page.locator('tbody td').nth(1)).toHaveText('7')
  await expect(page.locator('tbody td').nth(2)).toHaveText('4')
})

test('SQL metadata import displays eligibility and rejects names',async({page})=>{
  await page.goto('/')
  await page.getByLabel('Switch language').click()
  await page.getByTestId('mode').selectOption('sql-columns')
  await page.getByTestId('exit').selectOption('0')
  const rows=Array.from({length:26},(_,i)=>({schema_version:1,column:i+1,auditable:i%2===0}))
  await page.getByTestId('file').setInputFiles({name:'columns.jsonl',mimeType:'application/json',buffer:Buffer.from(rows.map(r=>JSON.stringify(r)).join('\n'))})
  await expect(page.getByTestId('sql-eligible')).toHaveText('13 / 26')
  await expect(page.getByTestId('sql-columns').locator('tr')).toHaveCount(25)
  await page.getByRole('button',{name:'Next',exact:true}).click()
  await expect(page.getByTestId('sql-columns').locator('tr')).toHaveCount(1)
  await page.getByTestId('file').setInputFiles({name:'named.jsonl',mimeType:'application/json',buffer:Buffer.from(JSON.stringify({...rows[0],name:'PRIVATE_TEST'}))})
  await expect(page.getByRole('alert')).toHaveText('Unsupported report structure.')
  await expect(page.locator('body')).not.toContainText('PRIVATE_TEST')
})


test('SQLite full-copy report displays constraint block without migration action',async({page})=>{
  await page.goto('/')
  await page.getByLabel('Switch language').click()
  await page.getByTestId('mode').selectOption('constraints')
  await page.getByTestId('exit').selectOption('1')
  await page.getByTestId('file').setInputFiles({name:'rehearsal.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify({schema_version:1,kind:'constraint_rehearsal',copy_only:true,scanned:2,text_rows:2,changed:1,constraint_blocked:true,rollback_verified:true}))})
  await expect(page.getByTestId('constraint-status')).toContainText('blocked by a database constraint')
  await expect(page.getByTestId('constraint-rollback')).toContainText('verified in report')
  await expect(page.getByRole('button',{name:'Execute migration'})).toHaveCount(0)
})
